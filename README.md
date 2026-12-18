# YouTube Interview Question Extractor

Turn interview-preparation videos on YouTube into a clean, de-duplicated checklist of interview questions.

It fetches each video's transcript, asks an LLM (OpenAI `gpt-4o-mini`) to pull out every question asked in it, tags each by difficulty, removes duplicates across videos, and writes the result to Markdown and JSON.

```
videos.txt  ->  transcripts  ->  LLM  ->  questions.md + questions.json
```

## Features

- Accepts full YouTube URLs (`watch?v=`, `youtu.be/`, `shorts/`, `embed/`) or bare 11-character video IDs
- Caches transcripts in `transcripts/`, so re-runs don't fetch them again
- Tags each question: `[basic]`, `[intermediate]`, `[advanced]` or `[scenario]`
- Removes duplicate questions across all videos
- Markdown output uses checkboxes (`- [ ]`), so you can tick off questions as you practise
- Skips videos without a transcript and carries on with the rest

## Requirements

- Python 3.9+
- An OpenAI API key

## Setup

```bash
pip install youtube-transcript-api openai python-dotenv
```

Create a `.env` file next to the script:

```
OPENAI_API_KEY=sk-...
```

## Usage

1. Make a `videos.txt` with one URL or video ID per line. Lines starting with `#` are ignored.

```
# Angular interview videos
https://www.youtube.com/watch?v=XXXXXXXXXXX
https://youtu.be/YYYYYYYYYYY
ZZZZZZZZZZZ
```

2. Run it:

```bash
python extract_questions.py videos.txt
python extract_questions.py videos.txt --topic "Angular"
python extract_questions.py videos.txt --topic "System Design" --out system-design.md
```

### Options

| Option | Default | Description |
|---|---|---|
| `list_file` | (required) | Text file with video URLs or IDs |
| `--topic` | `software engineering` | Topic named in the prompt and the output title |
| `--out` | `questions.md` | Markdown output file; a `.json` file with the same name is written too |

## Output

`questions.md`:

```markdown
# Angular interview questions

42 unique questions from 3 videos

## https://youtu.be/XXXXXXXXXXX

- [ ] What is the difference between a component and a directive? [basic]
- [ ] How does change detection work with OnPush? [advanced]
```

`questions.json`: a flat list of all unique questions.

Console output shows a count per video, for example `XXXXXXXXXXX: 18 questions, 15 new`.

## How it works

1. **Read sources** from the list file and extract video IDs.
2. **Fetch transcripts** with `youtube-transcript-api` (English, Indian English, US English, then Hindi), cached in `transcripts/<id>.txt`.
3. **Extract questions** by sending the transcript (cut at 100,000 characters) to `gpt-4o-mini` at temperature 0.
4. **De-duplicate** by normalising each question (lower-case, no tags or punctuation).
5. **Write** Markdown grouped by video, plus JSON.

## Configuration

- Change the model with `MODEL` at the top of the script.
- Change the extraction rules in `PROMPT`.

## Limitations

- Videos with captions turned off can't be processed.
- Auto-generated captions can be noisy, so some questions may be slightly off.
- Duplicates are matched on exact wording after normalisation; reworded duplicates can slip through.
- Each video is one API call, so costs scale with the number and length of videos.

## Project structure

```
.
├── extract_questions.py
├── videos.txt
├── .env              # not committed
├── transcripts/      # cache, created on first run
├── questions.md      # output
└── questions.json    # output
```

## License

MIT
