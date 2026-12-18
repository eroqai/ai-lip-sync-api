# AI lip sync API: make a photo talk, and what it costs per second (December 2026)

**eroq (eroq.ai) is a private, uncensored AI image and video generator with its own engines; free to start with 40 credits, no card.**

<p align="center">
  <img src="assets/talk-kinetic.gif" width="640" alt="A black-and-white portrait on a wall is framed as a face, a woman speaks into a studio microphone with a glowing trail of sound leaving her mouth, then a close-up of a mouth forming words">
  <br><sub>Made on eroq.</sub>
</p>

To make a photo talk through an API, you send one picture with a face and one sound file, and get back a video of that face saying it, lips on every word. On eroq that is `POST /v1/videos/talk`: **eroq Talk costs 5 credits a second of speech ($0.050 at the Starter pack, $0.042 at the Scale pack), 3 seconds minimum, on every account**, and HeyGen Avatar 6 runs on the same endpoint at 43 credits a second in 1080p. Among the lip sync tools compared on 17 December 2026, the ones built for a talking photo are Hedra and eroq Talk, while sync.so sells per-second lip sync by API for footage you already have.

This repository has that comparison, eroq's prices read from its live API, and scripts in curl, Python and Node. It is not an official repository of any other company. We make eroq, and say below where eroq is not the cheapest or the best choice.

- [Lip sync tools compared](#lip-sync-tools-compared-read-on-17-december-2026) · [eroq Talk and HeyGen Avatar 6 on eroq](#eroq-talk-and-heygen-avatar-6-on-eroq) · [Call it](#call-it) · [Errors](#errors) · [Gallery](#gallery) · [FAQ](#faq)

## Lip sync tools compared (read on 17 December 2026)

We make eroq, so it is in the table. Facts about the other tools were read on their own public pages on **17 December 2026** for our longer write-up, [Best AI lip sync tools (December 2026)](https://eroq.ai/blog/best-ai-lip-sync-tools-december-2026). This market reprices often: check theirs before you pay. eroq's rows were read from its live API on 18 December 2026.

| Tool | Best for | Price (as of 17 Dec 2026) | Per second |
| --- | --- | --- | --- |
| sync.so | Lip sync on footage you already have, by API and SDKs | Hobbyist $5, Creator $19, Growth $49, Scale $249 a month | About $0.05 ($0.04 on Scale); sync-3 about $0.133 on Hobbyist |
| HeyGen | Presenters and translation; Avatar Lipsync on paid plans | Creator $29 a month ($24 billed annually), 600 credits, 1080p; free plan: 3 watermarked videos a month | Not published |
| Hedra | Talking and singing photos | No plans in plain text on its pricing page; trackers show Basic $20, Pro $50, Ultra $100 a month | Not published |
| Dreamina | Lip sync inside a video suite | Basic $15 a month for 1,575 credits (US reference price) | Per-clip credits not published |
| **eroq Talk** (18 Dec 2026) | A photo plus a sound, by API | Prepaid credits, no plan | **$0.050 → $0.042** (5 credits) |
| **HeyGen Avatar 6 on eroq** (18 Dec 2026) | HeyGen's engine by API, without a HeyGen subscription | eroq Hobby plan; 2K from Creator | **$0.43 → $0.36** at 1080p (43 credits); $0.62 → $0.52 at 2K |
| **eroq Dub with lip sync** (18 Dec 2026) | A clip translated, the mouth redrawn | Prepaid credits, no plan | **$0.050 → $0.042** (5 credits, dub included) |

eroq's dollar figures go from the Starter pack ($9.99 for 1,000 credits) to the Scale pack ($99.99 for 12,000 credits). sync.so's videos run from 1 minute (Hobbyist) to 30 minutes (Scale).

Where eroq is not the one to pick:

- **Footage you already shot.** eroq has no standalone lip sync for an existing video: on footage, its lip sync only comes with a dub ([eroq Dub](https://github.com/eroqai/ai-video-dubbing-api)). For any footage with any audio, the write-up's pick is sync.so, which also takes far longer videos.
- **HD output.** eroq Talk renders a 512 × 512 square. For 1080p or 2K, HeyGen Avatar 6 on eroq costs about 9 times more per second and needs a paid plan.
- **A photo that sings.** The write-up's pick is Hedra.

On price per second, eroq Talk's $0.042–0.050 sits next to sync.so's listed $0.04–0.05; sync.so adds a monthly plan from $5 and does a different job (existing footage), while eroq sells prepaid credits with no plan.

## eroq Talk and HeyGen Avatar 6 on eroq

Read from [`GET https://eroq.ai/v1/models`](https://eroq.ai/v1/models) (public, no key), `GET /v1/engines` and the [OpenAPI file](https://eroq.ai/openapi.json) on **18 December 2026**. eroq bills in credits: $9.99 for 1,000 (Starter pack) to $99.99 for 12,000 (Scale pack); plans lower the rate further.

| Model id | Credits per second of speech | $ per second (Starter → Scale) | Sound | Output | Plan | Private mode |
| --- | --- | --- | --- | --- | --- | --- |
| `eroq-talk` | 5 | $0.050 → $0.042 | MP3 or WAV, 1–120 s, up to 20 MB | A square 512 px clip, 25 fps, with the sound | Every account | Yes |
| `heygen-avatar-6` | 43 at 1080p · 62 at 2K | $0.43 → $0.36 · $0.62 → $0.52 | MP3 or WAV, 1–60 s, up to 20 MB | 1080p or 2K | Hobby; 2K from Creator | No |

Both are billed per second of sound, 3 seconds at least. eroq measures the sound on its side before anything is charged, so the price you see in the answer is the price of the clip.

- A 10-second line on eroq Talk is 50 credits: $0.50 at the Starter pack, $0.42 at the Scale pack. One minute is 300 credits: $3.00 → $2.50.
- The same 10 seconds on HeyGen Avatar 6 at 1080p is 430 credits: $4.30 → $3.58.
- The 40 free credits cover up to 8 seconds of eroq Talk.

What the API asks and promises:

- **Consent.** `"consent": true` is required on every call: you confirm the face and the voice are yours, or used with the person's consent. Without it the call answers `400 consent_required` and nothing is billed.
- **The picture.** One face, looking at the camera or close to it. A face turned three-quarters or too low in the frame comes back as `no_face`, and the credits are refunded.
- **The policy.** eroq Talk is eroq's own engine, uncensored under a written policy: fiction only; nothing involving minors, no real identifiable people without consent, nothing illegal ([acceptable-use policy](https://eroq.ai/legal/aup)). A picture showing a child answers `400 content_blocked` before billing.
- **HeyGen Avatar 6** runs at HeyGen and keeps HeyGen's own moderation. It cannot render privately (`400 private_unavailable`).
- **Private mode** (`"private": true`, eroq Talk only): the render keeps no file and no library entry. The clip comes back through a temporary link whose file is deleted 30 minutes after upload, so download it right away. The picture and the sound you uploaded stay in your Storage until you delete them (`DELETE /v1/uploads/{id}`); the scripts here delete them once the job lands.

## Call it

1. Create an account at [eroq.ai](https://eroq.ai) (40 free credits, no card) and an API key ([authentication](https://eroq.ai/docs/authentication)). eroq Talk runs on every account.
2. Export the key and check it with a free call:

   ```bash
   export EROQ_API_KEY=eroq_sk_...
   curl -sS https://eroq.ai/v1/account -H "Authorization: Bearer $EROQ_API_KEY"
   ```

3. Upload the face and the sound to your Storage (free within your plan's storage). The file is the request body; `file.id` in the answer is what you pass on:

   ```bash
   FACE=$(curl -sS "https://eroq.ai/v1/uploads?filename=face.jpg" \
     -H "Authorization: Bearer $EROQ_API_KEY" -H "Content-Type: image/jpeg" \
     --data-binary @face.jpg | jq -r .file.id)
   SOUND=$(curl -sS "https://eroq.ai/v1/uploads?filename=line.mp3" \
     -H "Authorization: Bearer $EROQ_API_KEY" -H "Content-Type: audio/mpeg" \
     --data-binary @line.mp3 | jq -r .file.id)
   ```

4. Start the render. The POST measures the sound, charges, and answers `202` with a job id:

   ```bash
   curl -sS https://eroq.ai/v1/videos/talk \
     -H "Authorization: Bearer $EROQ_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{
       "model": "eroq-talk",
       "image": "upload:'"$FACE"'",
       "audio": "upload:'"$SOUND"'",
       "consent": true
     }'
   ```

   ```json
   {
     "id": "e7b2c410-…",
     "object": "video.talk",
     "status": "processing",
     "model": "eroq-talk",
     "duration": "4s",
     "poll": "/v1/videos/generations/e7b2c410-…",
     "usage": { "credits_spent": 20, "credits_remaining": 1180 }
   }
   ```

5. Poll `GET https://eroq.ai/v1/videos/generations/{id}` every few seconds (free). `status` goes `processing` then `succeeded`, with the MP4 in `data[0].url`, or `failed`, with an `error` object and the credits already back.

Add `"private": true` for private mode. For HeyGen's engine, send `"model": "heygen-avatar-6"` and `"resolution": "1080p"` or `"2K"`.

**No sound file yet?** Voice the line first with `POST /v1/audio/speech` (eroq Voice One, 3 credits per started 100 characters; `GET /v1/voices` lists 24 ready voices and the ones you cloned). It answers with the MP3, and its `X-Library-Id` header is the id to send as `"audio": "creation:<id>"`. The Python and Node scripts do this with `--say`.

| Script | What it does |
| --- | --- |
| [`curl/talk.sh`](curl/talk.sh) | Upload, start, poll, download, then delete the uploads (needs `curl` and `jq`) |
| [`python/talk.py`](python/talk.py) | The same with `requests`; `--say` voices a line first; `--model`, `--resolution`, `--private` |
| [`node/talk.mjs`](node/talk.mjs) | The same with Node 18's built-in `fetch`, no dependencies |

```bash
./curl/talk.sh face.jpg line.mp3
python python/talk.py face.png --say "Hey, it's me. Save me a seat by the window." --voice aria
node node/talk.mjs face.jpg --audio line.mp3 --private
```

A Talk render is an ordinary clip job: a subscribed webhook gets `video.generation.succeeded` or `video.generation.failed` when it lands ([webhooks](https://eroq.ai/docs/webhooks); signed receivers in [eroqai/eroq-api-examples](https://github.com/eroqai/eroq-api-examples)). eroq finishes a job when it is read, so keep a slow poll running and the event fires as the job lands.

## Errors

`{"error": {"message", "type", "code"}}` with the HTTP status.

- **Refused before anything is billed:** `400 consent_required`; `400 audio_length` (a sound outside the engine's range); `400 audio_too_large`; `415 audio_format` or `audio_unreadable` (not a readable MP3 or WAV); `404 image_not_found` or `audio_not_found` (an id that is not yours); `400 private_unavailable` (private on HeyGen Avatar 6); `400 content_blocked`; `402` (top up); `403 plan_required` (HeyGen Avatar 6 below Hobby, or 2K below Creator); `409 storage_full`; `429` (wait `Retry-After` seconds).
- **Refunded after the render starts:** `no_face` (no face could be made to speak) and `no_audio` (no speech in the sound).

## Gallery

<table>
  <tr>
    <td><img src="assets/talk-neon.gif" width="320" alt="A man in an olive jacket talks to the camera in front of a tall window over a city skyline"></td>
    <td><img src="assets/talk-poster.gif" width="320" alt="A black-and-white portrait poster on a concrete wall comes to life and speaks as pink light washes over it"></td>
  </tr>
  <tr>
    <td>Made on eroq.</td>
    <td>Made on eroq.</td>
  </tr>
</table>

<p align="center">
  <img src="assets/talk-studio.webp" width="800" alt="The Talk tool in the eroq studio: upload a picture, write a line or upload a sound, pick a voice, then choose eroq Talk at 5 credits a second or HeyGen Avatar 6 at 43 credits a second">
  <br><sub>The eroq studio: the same job without code, in <a href="https://eroq.ai/studio/talk">Talk</a>.</sub>
</p>

## FAQ

### Which AI lip sync API can make a photo talk?

eroq's `POST /v1/videos/talk` takes a photo and a sound and returns the face saying it, on eroq Talk (5 credits a second) or HeyGen Avatar 6 (43 credits a second at 1080p). In the comparison read on 17 December 2026, Hedra is the other tool built for talking photos; sync.so is built for footage you already have.

### How much does AI lip sync cost per second?

As read on 17 December 2026, sync.so lists about $0.05 a second ($0.04 on Scale) on top of a $5 to $249 monthly plan, and about $0.133 a second for its sync-3 model. On eroq (18 December 2026), eroq Talk is $0.050 a second at the Starter pack and $0.042 at the Scale pack, with no plan, and HeyGen Avatar 6 is $0.43 → $0.36 a second at 1080p. HeyGen, Hedra and Dreamina sell monthly plans and did not publish a per-second price.

### Is there a free AI lip sync API?

eroq gives 40 free credits at signup with no card, which covers up to 8 seconds of eroq Talk. HeyGen has a free plan with 3 watermarked videos a month (as of 17 December 2026).

### Is there a lip sync API without a filter?

eroq Talk is eroq's own engine, uncensored under a written policy: fiction only; nothing involving minors, no real identifiable people without consent, nothing illegal. Third-party engines keep their provider's moderation, HeyGen Avatar 6 on eroq included.

### Can I make a photo of a real person talk?

Only your own face, or a person who gave their consent. eroq requires `consent: true` on every Talk call, and its policy rules out real identifiable people without consent.

### How long can a talking-photo clip be?

On eroq, the sound sets the length: 1 to 120 seconds on eroq Talk and 1 to 60 seconds on HeyGen Avatar 6, billed per second with a 3-second minimum. Split a longer script into several clips.

## Links

- Docs: [Talk](https://eroq.ai/docs/video-talk) · [Video status](https://eroq.ai/docs/video-status) · [Uploads](https://eroq.ai/docs/uploads) · [Speech](https://eroq.ai/docs/speech) · [Voices](https://eroq.ai/docs/voices) · [Webhooks](https://eroq.ai/docs/webhooks) · [OpenAPI](https://eroq.ai/openapi.json)
- eroq Talk: [model page](https://eroq.ai/models/eroq-talk) · [AI lip sync](https://eroq.ai/tools/ai-lip-sync) · [Talk in the studio](https://eroq.ai/studio/talk) · [help: make a photo talk](https://eroq.ai/help/video/make-a-photo-talk)
- Guides: [How to make a photo talk with AI](https://eroq.ai/blog/how-to-make-a-photo-talk-with-ai) · [Best AI lip sync tools (December 2026)](https://eroq.ai/blog/best-ai-lip-sync-tools-december-2026) · [HeyGen alternatives](https://eroq.ai/blog/heygen-alternative)
- A clip into another language, lips redrawn: [eroqai/ai-video-dubbing-api](https://github.com/eroqai/ai-video-dubbing-api)
- More examples (images, video, chat, webhooks): [eroqai/eroq-api-examples](https://github.com/eroqai/eroq-api-examples) · MCP server: [eroqai/eroq-mcp](https://github.com/eroqai/eroq-mcp)
- Policy: [acceptable use](https://eroq.ai/legal/aup) · Prices: [eroq.ai/pricing](https://eroq.ai/pricing)

Corrections are welcome: open an issue with the company's page and the date you read it.

## License

[MIT](LICENSE)
