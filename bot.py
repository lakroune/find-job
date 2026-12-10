import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus, urljoin

import aiohttp
import discord
from bs4 import BeautifulSoup
from discord import app_commands
from discord.ext import tasks
from dotenv import load_dotenv

load_dotenv()
SEEN_FILE = Path("seen_jobs.json")


@dataclass
class Job:
    title: str
    company: str
    location: str
    url: str
    source: str


# These public search pages are intentionally kept in one place so sources can
# be changed or disabled without touching the Discord commands.
SOURCE_TEMPLATES = {
    "Rekrute": "https://www.rekrute.com/offres.html?s=1&p=1&o=1&keyword={query}",
    "Emploi.ma": "https://www.emploi.ma/recherche-jobs-maroc/{query}",
    "Bayt": "https://www.bayt.com/en/morocco/jobs/{query}/",
    "EmploiBoost": "https://www.emploiboost.ma/en/jobs?search={query}",
    "Dreamjob": "https://www.dreamjob.ma/?s={query}",
    "MarocAnnonces": "https://www.marocannonces.com/maroc/offres-emploi/{query}.html",
    "Indeed Maroc": "https://ma.indeed.com/jobs?q={query}&l=Maroc",
    "ANAPEC": "https://anapec.org/",
    "Emploi Public": "https://www.emploi-public.ma/",
}


def build_search_url(source: str, query: str) -> str:
    return SOURCE_TEMPLATES[source].format(query=quote_plus(query))


async def fetch_jobs(
    query: str,
    location: str,
    contract: str,
    fallback: bool = True,
    sources: list[str] | None = None,
) -> list[Job]:
    """Fetch a small result set from public pages.

    Sites may change their HTML structure; selectors are deliberately generic
    and failures from one source do not stop the other source.
    """
    search_text = " ".join(part for part in (query, location, contract) if part)
    selected_sources = sources or list(SOURCE_TEMPLATES)
    timeout = aiohttp.ClientTimeout(total=8)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; JobAlertBot/1.0)"}

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async def fetch_source(source: str) -> list[Job]:
            try:
                search_url = build_search_url(source, search_text)
                async with session.get(search_url) as response:
                    if response.status != 200:
                        return []
                    html = await response.text(errors="ignore")
                soup = BeautifulSoup(html, "html.parser")
                found: list[Job] = []
                for link in soup.select("a[href]"):
                    title = " ".join(link.get_text(" ", strip=True).split())
                    href = urljoin(search_url, link.get("href", ""))
                    if len(title) < 8 or not href.startswith("http"):
                        continue
                    if any(word in title.lower() for word in ("stage", "pfe", "cdi", "cdd", "travail", "poste", "dévelop", "developer", "emploi", "ingénieur", "engineer", "job", "recrut", "offre")):
                        found.append(Job(title, "À vérifier", location or "Maroc", href, source))
                return found
            except (aiohttp.ClientError, TimeoutError):
                return []

        batches = await asyncio.gather(*(fetch_source(source) for source in selected_sources))
        jobs = [job for batch in batches for job in batch]

    unique: dict[str, Job] = {}
    for job in jobs:
        unique.setdefault(job.url, job)
    # Keep the results diversified: one source must not fill the whole DM.
    by_source: dict[str, list[Job]] = {source: [] for source in selected_sources}
    for job in unique.values():
        by_source.setdefault(job.source, []).append(job)

    selected: list[Job] = []
    for source in selected_sources:
        selected.extend(by_source[source][:2])

    if fallback:
        # Always return useful public search links when a site's HTML is
        # blocked or changed. No login or private data is used.
        for source in selected_sources:
            if not by_source[source]:
                selected.append(Job(
                    f"Ouvrir la recherche sur {source}",
                    "Source externe",
                    location or "Maroc",
                    build_search_url(source, search_text),
                    source,
                ))

    return selected[:10]


class JobBot(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.seen_jobs = self.load_seen_jobs()
        self.monitor_initialized = bool(self.seen_jobs)
        self.monitor_source_index = 0

    async def setup_hook(self) -> None:
        await self.tree.sync()
        self.job_monitor.start()

    async def on_ready(self) -> None:
        print(f"Connected as {self.user} ({self.user.id})")

    @staticmethod
    def load_seen_jobs() -> set[str]:
        try:
            return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return set()

    def save_seen_jobs(self) -> None:
        SEEN_FILE.write_text(json.dumps(sorted(self.seen_jobs)), encoding="utf-8")

    @tasks.loop(minutes=1)
    async def job_monitor(self) -> None:
        # Search broadly: jobs and internships in Morocco, without a city or
        # contract filter. LinkedIn is intentionally excluded from scraping.
        source_names = list(SOURCE_TEMPLATES)
        source = source_names[self.monitor_source_index % len(source_names)]
        self.monitor_source_index += 1
        print(f"Monitor: searching {source}")
        jobs = await fetch_jobs("emploi Maroc", "Maroc", "", fallback=False, sources=[source])
        if not jobs:
            print(f"Monitor: no readable stage jobs found on {source}")
            return

        new_jobs = [job for job in jobs if job.url not in self.seen_jobs]
        self.seen_jobs.update(job.url for job in jobs)
        self.save_seen_jobs()
        if not new_jobs:
            print(f"Monitor: no new jobs on {source}")
            return

        try:
            owner = (await self.application_info()).owner
            embeds = []
            for job in new_jobs[:10]:
                embed = discord.Embed(title=job.title[:256], url=job.url, color=discord.Color.green())
                embed.add_field(name="الشركة", value=job.company, inline=True)
                embed.add_field(name="المكان", value=job.location, inline=True)
                embed.set_footer(text=f"Stage Maroc · {job.source}")
                embeds.append(embed)
            await owner.send(content=f"لقيت {len(new_jobs)} عروض Stage جديدة فالمغرب 🚀", embeds=embeds)
            print(f"Monitor: sent {len(new_jobs)} new jobs from {source}")
        except (discord.Forbidden, discord.HTTPException) as error:
            print(f"Monitor: could not send DM: {error}")

    @job_monitor.before_loop
    async def before_job_monitor(self) -> None:
        await self.wait_until_ready()


bot = JobBot()


@bot.tree.command(name="jobs", description="قلب على عروض stage و CDI فالمغرب")
@app_commands.describe(
    keyword="المجال أو المهارة، مثال: Python developer",
    location="المدينة، مثال: Casablanca",
    contract="نوع العقد: stage أو cdi أو خليه خاوي",
)
async def jobs_command(interaction: discord.Interaction, keyword: str, location: str = "Maroc", contract: str = "") -> None:
    await interaction.response.defer(thinking=True)
    results = await fetch_jobs(keyword, location, contract)
    if not results:
        await interaction.followup.send("ما لقيتش نتائج دابا. جرّب كلمات أخرى أو مدينة أخرى.", ephemeral=True)
        return

    embeds = []
    for job in results:
        embed = discord.Embed(title=job.title[:256], url=job.url, color=discord.Color.blue())
        embed.add_field(name="الشركة", value=job.company, inline=True)
        embed.add_field(name="المكان", value=job.location, inline=True)
        embed.set_footer(text=f"Source: {job.source}")
        embeds.append(embed)

    try:
        await interaction.user.send(
            content=f"لقيت {len(embeds)} عروض لـ **{keyword}** فـ {location}.",
            embeds=embeds[:10],
        )
        await interaction.followup.send("صيفطت ليك العروض فـ DM الخاص ✅", ephemeral=True)
    except discord.Forbidden:
        await interaction.followup.send(
            "ما قدرتش نصيفط DM. حلّ Direct Messages ديال السيرفر وجرب الأمر من جديد.",
            ephemeral=True,
        )


token = os.getenv("DISCORD_TOKEN")
if not token or token == "put_your_discord_bot_token_here":
    raise RuntimeError("DISCORD_TOKEN ناقص. نسخ .env.example إلى .env وحط التوكن ديالك.")

bot.run(token)

