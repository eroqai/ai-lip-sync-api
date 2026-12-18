#!/usr/bin/env python3
"""Make a photo talk through the eroq API (POST /v1/videos/talk), poll the job, save the MP4.

    export EROQ_API_KEY=eroq_sk_...
    python talk.py face.jpg --audio line.mp3
    python talk.py face.png --say "Hey, it's me. Save me a seat by the window." --voice aria
    python talk.py face.webp --audio line.wav --private
    python talk.py face.jpg --audio line.mp3 --model heygen-avatar-6 --resolution 1080p

Engines (live prices: GET /v1/models):
  eroq-talk        5 credits a second of sound, 3 s billed at least; every account;
                   a square 512 px clip; sound of 1 to 120 s; private mode allowed.
  heygen-avatar-6  43 credits a second at 1080p, 62 at 2K; Hobby plan (2K from Creator);
                   sound of 1 to 60 s; moderated by HeyGen; never private.

The face is a PNG, JPEG or WebP with one face looking at the camera. The sound is an
MP3 or WAV; eroq measures it before anything is billed. --say voices a line first with
POST /v1/audio/speech (eroq Voice One: 3 credits per started 100 characters) and passes
the saved line on as `creation:<id>`.

Every call sends consent: true: only use a face and a voice that are yours, or that you
have the person's consent to use.

Files are uploaded to your eroq Storage (free within your plan's storage) and deleted
again once the job lands, unless you pass --keep-uploads.

Docs: https://eroq.ai/docs/video-talk  ·  https://eroq.ai/docs/video-status  ·  https://eroq.ai/docs/speech
"""

import argparse
import os
import sys
import time

import requests

API = os.environ.get("EROQ_API_URL", "https://eroq.ai").rstrip("/") + "/v1"
TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
}


def client() -> requests.Session:
    key = os.environ.get("EROQ_API_KEY")
    if not key:
        sys.exit("Set EROQ_API_KEY first (see https://eroq.ai/docs/authentication).")
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {key}"
    return session


def request(session: requests.Session, method: str, path: str, **kwargs) -> requests.Response:
    """One API call. Waits out a 429 (Retry-After) and stops on an error answer."""
    body = kwargs.get("data")
    while True:
        if hasattr(body, "seek"):
            body.seek(0)  # a file body is sent again from its start after a 429
        res = session.request(method, API + path, timeout=300, **kwargs)
        if res.status_code == 429:
            wait = float(res.headers.get("Retry-After", "10"))
            print(f"rate limited, retrying in {wait:g}s", file=sys.stderr)
            time.sleep(wait)
            continue
        if res.status_code >= 400:
            try:
                error = res.json().get("error", {})
            except ValueError:
                error = {"message": res.text[:200]}
            raise SystemExit(f"HTTP {res.status_code} {error.get('code')}: {error.get('message')}")
        return res


def upload(session: requests.Session, path: str, name: str = "") -> str:
    """Upload a file as the raw request body (streamed to storage); returns its id."""
    content_type = TYPES.get(os.path.splitext(name or path)[1].lower())
    if not content_type:
        sys.exit(f"{path}: the face must be a .jpg, .png or .webp, the sound an .mp3 or .wav")
    with open(path, "rb") as body:
        res = request(session, "POST", "/uploads", params={"filename": name or os.path.basename(path)},
                      data=body, headers={"Content-Type": content_type})
    return res.json()["file"]["id"]


def voice_line(session: requests.Session, text: str, voice: str, model: str, private: bool) -> str:
    """Voice a line with POST /v1/audio/speech; returns a media key for `audio`."""
    body = {"model": model, "input": text, "voice": voice}
    if private:
        body["private"] = True  # the line is not saved to your Library either
    res = request(session, "POST", "/audio/speech", json=body)
    print(f"voiced the line: {res.headers.get('X-Credits-Spent')} credits")
    library_id = res.headers.get("X-Library-Id")
    if library_id:
        return f"creation:{library_id}"
    # No library copy (a private line): upload the MP3 that came back instead
    path = "line.mp3"
    with open(path, "wb") as out:
        out.write(res.content)
    return f"upload:{upload(session, path)}"


def wait_for(session: requests.Session, job_id: str, every: float = 5, timeout: float = 1800) -> dict:
    """Poll the job until it lands; returns the final job."""
    deadline = time.monotonic() + timeout
    last_phase = None
    while time.monotonic() < deadline:
        job = request(session, "GET", f"/videos/generations/{job_id}").json()
        if job["status"] in ("succeeded", "failed"):
            return job
        if job.get("phase") != last_phase:
            last_phase = job.get("phase")
            print(f"{job_id}: {last_phase or job['status']}")
        time.sleep(every)
    sys.exit(f"{job_id}: still processing after {timeout:.0f}s - poll it again later (job ids live 24 hours)")


def download(url: str, path: str) -> None:
    with requests.get(url, stream=True, timeout=300) as res:
        res.raise_for_status()
        with open(path, "wb") as out:
            for chunk in res.iter_content(chunk_size=1 << 20):
                out.write(chunk)


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a photo talk through the eroq API.")
    parser.add_argument("face", help="a PNG, JPEG or WebP with one face looking at the camera")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--audio", help="an MP3 or WAV file: what the face says")
    what.add_argument("--say", help="a line to voice first with POST /v1/audio/speech")
    parser.add_argument("--voice", default="aria", help="voice for --say (GET /v1/voices lists them)")
    parser.add_argument("--voice-model", default="eroq-voice-one", help="eroq-voice-one or eroq-voice-turbo")
    parser.add_argument("--model", default="eroq-talk", choices=["eroq-talk", "heygen-avatar-6"])
    parser.add_argument("--resolution", choices=["1080p", "2K"], help="heygen-avatar-6 only (eroq-talk renders 512p)")
    parser.add_argument("--private", action="store_true", help="eroq-talk only: no file and no library entry of the clip")
    parser.add_argument("--keep-uploads", action="store_true", help="keep the uploaded face and sound in your Storage")
    parser.add_argument("--out", default="talk.mp4")
    args = parser.parse_args()
    if args.private and args.model != "eroq-talk":
        sys.exit("--private works on eroq-talk only: heygen-avatar-6 runs at HeyGen.")

    session = client()
    uploads = [upload(session, args.face)]
    if args.say:
        audio = voice_line(session, args.say, args.voice, args.voice_model, args.private)
        if audio.startswith("upload:"):
            uploads.append(audio.split(":", 1)[1])
    else:
        uploads.append(upload(session, args.audio))
        audio = f"upload:{uploads[-1]}"

    body = {"model": args.model, "image": f"upload:{uploads[0]}", "audio": audio, "consent": True}
    if args.say:
        body["line"] = args.say  # shown in your Library, read by the content policy
    if args.resolution:
        body["resolution"] = args.resolution
    if args.private:
        body["private"] = True

    started = None
    landed = False
    try:
        started = request(session, "POST", "/videos/talk", json=body).json()
        usage = started.get("usage", {})
        print(f"{started['model']}, {started.get('duration')} of speech: {usage.get('credits_spent')} credits spent, "
              f"{usage.get('credits_remaining')} left - job {started['id']}")

        job = wait_for(session, started["id"])
        landed = True
        if job["status"] == "failed":
            error = job.get("error", {})
            sys.exit(f"failed ({error.get('code')}): {error.get('message')} - credits refunded")
        if not job.get("data"):
            sys.exit("succeeded, but the file is no longer served (a private clip is served for a short time only)")
        download(job["data"][0]["url"], args.out)
        print(f"saved {args.out} (rendered in {job.get('generation_ms', 0) / 1000:.0f}s)")
    except requests.RequestException as error:
        sys.exit(f"network error: {error}")
    finally:
        # Never while the job may still be rendering: it reads the face and the sound
        if not args.keep_uploads and (landed or started is None):
            for upload_id in uploads:
                session.delete(f"{API}/uploads/{upload_id}", timeout=60)


if __name__ == "__main__":
    main()
