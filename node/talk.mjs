#!/usr/bin/env node
// Make a photo talk through the eroq API (POST /v1/videos/talk), poll the job, save the MP4.
// Node 18 or later, no dependencies.
//
//   export EROQ_API_KEY=eroq_sk_...
//   node talk.mjs face.jpg --audio line.mp3
//   node talk.mjs face.png --say "Hey, it's me. Save me a seat by the window." --voice aria
//   node talk.mjs face.webp --audio line.wav --private
//   node talk.mjs face.jpg --audio line.mp3 --model heygen-avatar-6 --resolution 1080p
//
// Engines (live prices: GET /v1/models):
//   eroq-talk        5 credits a second of sound, 3 s billed at least; every account;
//                    a square 512 px clip; sound of 1 to 120 s; private mode allowed.
//   heygen-avatar-6  43 credits a second at 1080p, 62 at 2K; Hobby plan (2K from Creator);
//                    sound of 1 to 60 s; moderated by HeyGen; never private.
//
// The face is a PNG, JPEG or WebP with one face looking at the camera. The sound is an
// MP3 or WAV; eroq measures it before anything is billed. --say voices a line first with
// POST /v1/audio/speech (eroq Voice One: 3 credits per started 100 characters).
//
// Every call sends consent: true: only use a face and a voice that are yours, or that
// you have the person's consent to use.
//
// Files are uploaded to your eroq Storage (free within your plan's storage) and deleted
// again once the job lands, unless you pass --keep-uploads. This script reads each file
// into memory before sending it (fine for a picture and a sound of a few MB).
//
// Docs: https://eroq.ai/docs/video-talk  ·  https://eroq.ai/docs/video-status  ·  https://eroq.ai/docs/speech

import { createWriteStream } from 'node:fs'
import { readFile, writeFile } from 'node:fs/promises'
import { basename, extname } from 'node:path'
import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'
import { setTimeout as sleep } from 'node:timers/promises'
import { parseArgs } from 'node:util'

const API = `${(process.env.EROQ_API_URL ?? 'https://eroq.ai').replace(/\/$/, '')}/v1`
const KEY = process.env.EROQ_API_KEY
const TYPES = {
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
}

/** One API call. Waits out a 429 (Retry-After) and throws on an error answer; returns the Response. */
async function request(method, path, { json, body, headers = {} } = {}) {
  for (;;) {
    const res = await fetch(API + path, {
      method,
      headers: { Authorization: `Bearer ${KEY}`, ...(json ? { 'Content-Type': 'application/json' } : {}), ...headers },
      body: json ? JSON.stringify(json) : body,
    })
    if (res.status === 429) {
      const wait = Number(res.headers.get('retry-after') ?? 10)
      console.error(`rate limited, retrying in ${wait}s`)
      await sleep(wait * 1000)
      continue
    }
    if (!res.ok) {
      const data = await res.json().catch(() => ({}))
      throw new Error(`HTTP ${res.status} ${data.error?.code}: ${data.error?.message}`)
    }
    return res
  }
}

/** Upload a file as the raw request body; returns its id. */
async function upload(path) {
  const type = TYPES[extname(path).toLowerCase()]
  if (!type) throw new Error(`${path}: the face must be a .jpg, .png or .webp, the sound an .mp3 or .wav`)
  const res = await request('POST', `/uploads?filename=${encodeURIComponent(basename(path))}`, {
    body: await readFile(path),
    headers: { 'Content-Type': type },
  })
  return (await res.json()).file.id
}

/** Voice a line with POST /v1/audio/speech; returns { audio: media key, upload: id or null }. */
async function voiceLine(text, voice, model, isPrivate) {
  const res = await request('POST', '/audio/speech', { json: { model, input: text, voice, ...(isPrivate ? { private: true } : {}) } })
  console.log(`voiced the line: ${res.headers.get('x-credits-spent')} credits`)
  const libraryId = res.headers.get('x-library-id')
  const mp3 = Buffer.from(await res.arrayBuffer())
  if (libraryId) return { audio: `creation:${libraryId}`, upload: null }
  // No library copy (a private line): upload the MP3 that came back instead
  await writeFile('line.mp3', mp3)
  const id = await upload('line.mp3')
  return { audio: `upload:${id}`, upload: id }
}

/** Poll the job until it lands; returns the final job. */
async function waitFor(jobId, { every = 5000, timeout = 1_800_000 } = {}) {
  const deadline = Date.now() + timeout
  let lastPhase
  while (Date.now() < deadline) {
    const job = await (await request('GET', `/videos/generations/${jobId}`)).json()
    if (job.status === 'succeeded' || job.status === 'failed') return job
    if (job.phase !== lastPhase) {
      lastPhase = job.phase
      console.log(`${jobId}: ${lastPhase ?? job.status}`)
    }
    await sleep(every)
  }
  throw new Error(`${jobId}: still processing - poll it again later (job ids live 24 hours)`)
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      audio: { type: 'string' },
      say: { type: 'string' },
      voice: { type: 'string', default: 'aria' },
      'voice-model': { type: 'string', default: 'eroq-voice-one' },
      model: { type: 'string', default: 'eroq-talk' },
      resolution: { type: 'string' },
      private: { type: 'boolean', default: false },
      'keep-uploads': { type: 'boolean', default: false },
      out: { type: 'string', default: 'talk.mp4' },
    },
  })
  if (!KEY) throw new Error('Set EROQ_API_KEY first (see https://eroq.ai/docs/authentication).')
  const face = positionals[0]
  if (!face || Boolean(values.audio) === Boolean(values.say)) {
    throw new Error('Usage: node talk.mjs face.jpg (--audio line.mp3 | --say "text") [--voice aria] [--model eroq-talk|heygen-avatar-6] [--resolution 1080p|2K] [--private]')
  }
  if (values.private && values.model !== 'eroq-talk') throw new Error('--private works on eroq-talk only: heygen-avatar-6 runs at HeyGen.')

  const uploads = [await upload(face)]
  let audio
  if (values.say) {
    const voiced = await voiceLine(values.say, values.voice, values['voice-model'], values.private)
    audio = voiced.audio
    if (voiced.upload) uploads.push(voiced.upload)
  }
  else {
    uploads.push(await upload(values.audio))
    audio = `upload:${uploads.at(-1)}`
  }

  const body = { model: values.model, image: `upload:${uploads[0]}`, audio, consent: true }
  if (values.say) body.line = values.say // shown in your Library, read by the content policy
  if (values.resolution) body.resolution = values.resolution
  if (values.private) body.private = true

  let started = null
  let landed = false
  try {
    started = await (await request('POST', '/videos/talk', { json: body })).json()
    console.log(`${started.model}, ${started.duration} of speech: ${started.usage?.credits_spent} credits spent, ${started.usage?.credits_remaining} left - job ${started.id}`)

    const job = await waitFor(started.id)
    landed = true
    if (job.status === 'failed') throw new Error(`failed (${job.error?.code}): ${job.error?.message} - credits refunded`)
    const item = job.data?.[0]
    if (!item) throw new Error('succeeded, but the file is no longer served (a private clip is served for a short time only)')

    const res = await fetch(item.url)
    if (!res.ok) throw new Error(`download failed: HTTP ${res.status}`)
    await pipeline(Readable.fromWeb(res.body), createWriteStream(values.out))
    console.log(`saved ${values.out} (rendered in ${Math.round((job.generation_ms ?? 0) / 1000)}s)`)
  }
  finally {
    // Never while the job may still be rendering: it reads the face and the sound
    if (!values['keep-uploads'] && (landed || started === null)) {
      for (const id of uploads) await request('DELETE', `/uploads/${id}`).catch(() => {})
    }
  }
}

main().catch((error) => {
  console.error(error.message)
  process.exit(1)
})
