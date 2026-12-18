"""
Extract interview questions from YouTube videos (transcripts -> LLM -> questions.md).

Usage:
    pip install youtube-transcript-api openai python-dotenv
    # put OPENAI_API_KEY=sk-... in a .env file next to this script
    python extract_questions.py videos.txt            # one URL or video ID per line
    python extract_questions.py videos.txt --topic "Angular"
"""

import argparse
import json
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()
client = OpenAI()
MODEL = "gpt-4o-mini"

PROMPT = """You are given the transcript of a {topic} interview-preparation video.
Extract EVERY interview question that is asked, discussed or listed in it.

Rules:
- One question per line, phrased as a clean interviewer question ending with "?"
- Keep the original intent; fix grammar; drop filler ("so the next question is...")
- Do not answer the questions. Do not add questions that are not in the transcript.
- Add a short tag in brackets at the end: [basic] [intermediate] [advanced] [scenario]
- Output ONLY the questions, no headings, no numbering.

Transcript:
\"\"\"{transcript}\"\"\"
"""


def video_id(s: str) -> str:
    s = s.strip()
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", s)
    return m.group(1) if m else s


def fetch_transcript(vid: str) -> str:
    api = YouTubeTranscriptApi()
    try:
        t = api.fetch(vid, languages=["en", "en-IN", "en-US", "hi"])
    except Exception as e:
        raise RuntimeError(f"no transcript: {e}")
    return " ".join(s.text for s in t.snippets)


def extract(transcript: str, topic: str) -> list[str]:
    # keep prompt within budget; ~100k chars is plenty for a 40-min video
    transcript = transcript[:100_000]
    r = client.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(topic=topic, transcript=transcript)}],
    )
    lines = [l.strip(" -•*0123456789.") for l in r.choices[0].message.content.splitlines()]
    return [l for l in lines if l.endswith("?") or "?" in l]


def normalise(q: str) -> str:
    q = re.sub(r"\[.*?\]", "", q).lower()
    return re.sub(r"[^a-z0-9 ]", "", q).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("list_file")
    ap.add_argument("--topic", default="software engineering")
    ap.add_argument("--out", default="questions.md")
    args = ap.parse_args()

    sources = [l for l in Path(args.list_file).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    cache = Path("transcripts"); cache.mkdir(exist_ok=True)

    all_q, seen, sections = [], set(), []
    for src in sources:
        vid = video_id(src)
        cached = cache / f"{vid}.txt"
        try:
            if cached.exists():
                text = cached.read_text(encoding="utf-8")
            else:
                text = fetch_transcript(vid)
                cached.write_text(text, encoding="utf-8")
            qs = extract(text, args.topic)
        except Exception as e:
            print(f"! {vid}: {e}", file=sys.stderr)
            continue
        new = []
        for q in qs:
            key = normalise(q)
            if key and key not in seen:
                seen.add(key); new.append(q); all_q.append(q)
        print(f"{vid}: {len(qs)} questions, {len(new)} new")
        sections.append((vid, new))

    with Path(args.out).open("w", encoding="utf-8") as f:
        f.write(f"# {args.topic} interview questions\n\n{len(all_q)} unique questions from {len(sections)} videos\n\n")
        for vid, qs in sections:
            f.write(f"## https://youtu.be/{vid}\n\n")
            for q in qs:
                f.write(f"- [ ] {q}\n")
            f.write("\n")
    Path(args.out).with_suffix(".json").write_text(json.dumps(all_q, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(all_q)} unique questions -> {args.out}")


if __name__ == "__main__":
    main()