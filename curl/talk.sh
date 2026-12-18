#!/usr/bin/env bash
# Make a photo talk through the eroq API: upload the face and the sound, start the
# render, poll the job until it lands, download the MP4. Needs curl and jq.
#
#   export EROQ_API_KEY=eroq_sk_...
#   ./talk.sh face.jpg line.mp3
#   PRIVATE=1 ./talk.sh face.png line.wav                       # eroq-talk only: no file, no library entry
#   MODEL=heygen-avatar-6 RESOLUTION=1080p ./talk.sh face.jpg line.mp3
#
# eroq-talk: 5 credits a second of sound (3 s billed at least), every account,
#   a square 512 px clip; sound of 1 to 120 s.
# heygen-avatar-6: 43 credits a second at 1080p, 62 at 2K (Hobby plan; 2K from
#   Creator), moderated by HeyGen, never private; sound of 1 to 60 s.
# The sound is measured on eroq's side before anything is billed. Live prices: GET /v1/models.
#
# The request sends consent: true. Only use a face and a voice that are yours,
# or that you have the person's consent to use.
#
# The face and the sound are uploaded to your eroq Storage (free within your
# plan's storage) and deleted again once the job lands; KEEP_UPLOADS=1 keeps them.
# Docs: https://eroq.ai/docs/video-talk
set -euo pipefail
: "${EROQ_API_KEY:?Set EROQ_API_KEY (see https://eroq.ai/docs/authentication)}"
API="${EROQ_API_URL:-https://eroq.ai}/v1"
FACE="${1:?Usage: ./talk.sh face.jpg line.mp3}"
SOUND="${2:?Usage: ./talk.sh face.jpg line.mp3}"
MODEL="${MODEL:-eroq-talk}"
RESOLUTION="${RESOLUTION:-}"
PRIVATE="${PRIVATE:-0}"
AUTH="Authorization: Bearer $EROQ_API_KEY"
face_id=""
sound_id=""

mime() {
  case "$(tr '[:upper:]' '[:lower:]' <<<"${1##*.}")" in
    jpg|jpeg) echo image/jpeg ;;
    png) echo image/png ;;
    webp) echo image/webp ;;
    mp3) echo audio/mpeg ;;
    wav) echo audio/wav ;;
    *) echo "unsupported file: $1 (the face: jpg, png or webp; the sound: mp3 or wav)" >&2; return 1 ;;
  esac
}

# Upload one file as the raw request body (streamed to storage); prints its id.
upload() {
  local file=$1 type name answer
  type=$(mime "$file")
  name=$(jq -rn --arg name "$(basename "$file")" '$name | @uri')
  answer=$(curl -sS "$API/uploads?filename=$name" -H "$AUTH" -H "Content-Type: $type" --data-binary "@$file")
  if jq -e '.error' <<<"$answer" >/dev/null; then jq '.error' <<<"$answer" >&2; return 1; fi
  jq -r '.file.id' <<<"$answer"
}

# Delete the uploads once the job has landed (the render no longer needs them).
cleanup() {
  [ "${KEEP_UPLOADS:-0}" = 1 ] && return 0
  for id in $face_id $sound_id; do
    curl -sS -o /dev/null -X DELETE "$API/uploads/$id" -H "$AUTH" || true
  done
}

face_id=$(upload "$FACE")
sound_id=$(upload "$SOUND")
echo "uploaded upload:$face_id and upload:$sound_id"

body=$(jq -n --arg model "$MODEL" --arg image "upload:$face_id" --arg audio "upload:$sound_id" \
  --arg resolution "$RESOLUTION" --arg private "$PRIVATE" \
  '{model: $model, image: $image, audio: $audio, consent: true}
   + (if $resolution != "" then {resolution: $resolution} else {} end)
   + (if $private == "1" then {private: true} else {} end)')
started=$(curl -sS "$API/videos/talk" -H "$AUTH" -H "Content-Type: application/json" -d "$body")
if jq -e '.error' <<<"$started" >/dev/null; then jq '.error' <<<"$started"; cleanup; exit 1; fi
jq -r '"\(.model), \(.duration) of speech: \(.usage.credits_spent) credits spent, \(.usage.credits_remaining) left"' <<<"$started"
job=$(jq -r '.id' <<<"$started")

result=1
while :; do
  sleep 5
  state=$(curl -sS "$API/videos/generations/$job" -H "$AUTH")
  if jq -e '.error and (.status | not)' <<<"$state" >/dev/null; then
    [ "$(jq -r '.error.code' <<<"$state")" = rate_limited ] && continue
    jq '.error' <<<"$state"; break
  fi
  case "$(jq -r '.status' <<<"$state")" in
    succeeded)
      url=$(jq -r '.data[0].url // empty' <<<"$state")
      if [ -z "$url" ]; then echo "succeeded, but the file is no longer served"; break; fi
      curl -sS -o talk.mp4 "$url"
      echo "saved talk.mp4"
      result=0
      break ;;
    failed)
      jq '.error' <<<"$state"
      echo "the credits were refunded"
      break ;;
    *)
      echo "$job: $(jq -r '.phase // .status' <<<"$state")" ;;
  esac
done
cleanup
exit "$result"
