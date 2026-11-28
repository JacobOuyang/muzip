<h1><picture><source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg"><img src="docs/logo-light.svg" alt="MuZip" height="110"></picture></h1>

[![tests](https://github.com/JacobOuyang/muzip/actions/workflows/tests.yml/badge.svg)](https://github.com/JacobOuyang/muzip/actions/workflows/tests.yml) [![MIT licence](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**Agentic compression for photos.** Instead of shrinking the whole photo and hoping the detail survives, MuZip sends
a tiny sketch and lets the AI on the other end ask for exactly the parts it needs to answer your question. The photo
stays on your phone; what crosses the link is under a hundredth of it, as ordinary text messages.

Built on the Meta Model API: **Muse Spark** decides what to look at, **SAM 3.1** outlines it, **Muse Image** made
the test photos.

[![The MuZip demo video (2:49)](https://img.youtube.com/vi/WLSNYIcfzSI/maxresdefault.jpg)](https://www.youtube.com/watch?v=WLSNYIcfzSI)

**[Watch the demo video (2:49)](https://www.youtube.com/watch?v=WLSNYIcfzSI)** ·
**[See the side-by-side in your browser](https://jacobouyang.github.io/muzip/compare/)** (saved runs, nothing to install)

**Trying it, quickest first:**

1. **No install:** the [side-by-side](https://jacobouyang.github.io/muzip/compare/) shows real photos asked about three
   ways (the photo itself, WebP squeezed to MuZip's size, MuZip), with what each way sent and answered. The buttons
   along the top switch photos. These are saved runs, picked to show where MuZip wins; every question and result is in
   [evals/kit/THREE_WAYS.md](evals/kit/THREE_WAYS.md).
2. **Live, on your computer (about 2 minutes, a Meta Model API key):** [steps 1 and 2 below](#setup-and-installation), then open
   http://127.0.0.1:8765/closer, pick `real/texas_highway`, ask "It's night. What's the speed limit on this road?" and
   press **Ask by text**. You'll see each close-up Muse asks for and every text that crosses the network.
3. **Live, from WhatsApp:** step 3 below (a free Twilio sandbox and `cloudflared`).

## How it works

1. **The phone sends the question and a 128 px grey sketch of the photo** (a WebP, about 10 texts).
2. **Muse Spark looks and decides.** If it is sure, it answers. If not, it asks for a close-up (or a few at once, for
   two or three separate small things): a box on any view so far (the whole photo, or inside an earlier close-up), in
   colour or grey, at normal (128 px) or high (256 px) detail, and says what it wants to see there.
3. **The phone crops those parts of its own full-size photo,** each in its box's shape, and sends them back by itself,
   as text, in one message.
4. **SAM 3.1 outlines the thing on each close-up,** and Muse is told exactly where it sits in the whole photo. When
   Muse asks for something small inside a close-up, SAM places the box: Muse decides what to look at, SAM finds
   exactly where.
5. **Again, until Muse is sure,** within a budget (160 texts or 8 close-ups). It may not answer "can't tell" or
   "fairly sure" while it can still look, and a box that repeats a view it already has is refused with the reason.
   To tell two or three small symbols apart (dashboard warning lights), it closes in on each one by itself, at the
   photo's own pixels, asking for all of them in one round trip.

Classical compression keeps what your eye would notice, for anyone, for any question. MuZip keeps what this question
needs. On a photo of a highway taken from the car ("It's night. What's the speed limit?") it reads NIGHT 65 off a sign that
is a few pixels tall in the sketch, in 2.6 KB; WebP squeezed to the same size was never sure. On a shop's door ("When
is this store open on Saturday?") it reads one line of small print, "10am to 2pm", in 6.7 KB.

**A photo with no question** is a share: Muse picks the one part that matters, asks for it once in colour at high
detail, and sends the sketch with that part sharp, plus a sentence ("A fallen tree is lying on top of a grey SUV":
6.5 KB in all, where WhatsApp sent the photo as 659 KB). "@MuZip show me Alex's photo" is a share too. **A second question
about the same photo** starts from the close-ups the phone already sent, at no cost, so in a group chat each person's
question costs only what is new.

## Results

On a public benchmark (V* Bench: small things in ~2,250 px photos), MuZip is right on 55% of 40 questions with
an average of 107 texts (11 KB) and an estimated 2.3 minutes over SMS per question; the photo sent whole is right on 98%
at 863 KB, and the whole photo squeezed into WebP at 8-16 KB on 30-35%. **Adaptive detail** reaches 68% for about 40%
more texts (152 on average) and 2.6 minutes
([evals/bench/RESULTS.md](evals/bench/RESULTS.md)).

The charts compare two ways of sending close-ups. While Muse searches, it often asks for a close-up of a big area
(more than a quarter of the photo), where the thing it's looking for is still tiny:
- **Fixed detail** (the default): every close-up is 128 pixels across, unless Muse asks for more detail itself.
  55% right, 107 texts and 2.3 minutes per question on average.
- **Adaptive detail:** a close-up of a big area is sent 256 pixels across instead, so small things in it show twice as
  big and are easier to find. **It scores best: 68% right**, for 152 texts and 2.6 minutes per question on average
  (that close-up costs three to five times the texts). Per point of accuracy above guessing (cost per question ÷ (% right −
  39%), the last chart) it comes out cheapest of everything measured, though within noise of fixed detail.

Both are a toggle in the Mac and iPhone apps: **Adaptive detail** (off by default, since each question then takes
fewer texts and less time) and **Colour** (on by default; off sends every close-up grey, for fewer texts, which suits
reading a label more than naming a colour). The app sends the choice with the question.

![MuZip gets more right per byte than compressing the photo](evals/bench/charts/1_vs_compression.png)

![Sending sharper close-ups gets more right, but costs more texts](evals/bench/charts/2_settings.png)

![An answer takes about 2-3 minutes over SMS](evals/bench/charts/3_time.png)

![Cost per point of accuracy above guessing: MuZip is cheapest](evals/bench/charts/5_cost_per_accuracy.png)

The numbers behind every chart, and how answer time is estimated, are in [evals/bench/RESULTS.md](evals/bench/RESULTS.md).

## Conclusions

MuZip is for when sending the photo isn't an option. Over plain SMS, or any link where every text
counts, it answers questions about small details far more often than the same photo squeezed into the same number of
bytes, which mostly does no better than guessing. It isn't a substitute for the real photo: with a data connection,
send the full image, which is right almost every time. When MuZip misses, it's usually because its close-ups never
found the thing being asked about, not because it misread something it saw, so better searching is where its accuracy
will come from. Of its two settings, fixed detail is the sensible default when texts and waiting time matter. Adaptive
detail gets noticeably more questions right for more texts and a slightly longer wait, so turn it on when being right
matters more than cost. Per point of accuracy the two cost about the same. Over cell SMS a question takes a couple of
minutes. Over a satellite link today's MuZip would take on the order of an hour, which is too slow for an emergency
until it gets a leaner mode.

## How Meta's models are used

| Model | What it does here |
| --- | --- |
| **Muse Spark** | Looks at the sketch and every close-up so far and decides what it still needs to see: where, in colour or not, at what detail, and why. Answers once it is sure. Judges answers in the evals. |
| **SAM 3.1** | Outlines the thing Muse named on each close-up, so Muse knows exactly where it is in the whole photo. |
| **Muse Image** | Made the generated test photos (the prompts are in `sim/samples/hard/prompts.json`). |

What we learned about them:

- **SAM needs pixels.** It found nothing under about 20 px in the 128 px sketch, however it was enlarged or restored
  first. So Muse aims the first close-up from context, and SAM works on the close-ups
  ([evals/closer/RESULTS.md](evals/closer/RESULTS.md)).
- **Muse has to be told what it already has.** Without being told how much closer each view is, it asked eight times
  for the same view of a timetable. Without the rule against answering unsure, it gave up a shelf too early.

## Setup and installation

| To try | You need | Setup |
| --- | --- | --- |
| **The simulator** (a simulated phone, the side-by-side, a group chat) | Python 3.12, a Meta Model API key | 2 minutes |
| **MuZip over WhatsApp, from your phone** | the above, a Twilio account (free), `cloudflared`, WhatsApp on a phone | 15 minutes |
| **MuZip on a Mac** (the photo stays on the Mac, sent from your own WhatsApp) | all of the above, WhatsApp Desktop | 5 more minutes |
| The offline tests | Python 3.12 only | 1 minute |

### 1. Install (once)

```bash
git clone https://github.com/JacobOuyang/muzip.git && cd muzip
```

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Make a file called `.env` in the repo's folder (it is git-ignored) with your Meta Model API key. This one key runs
Muse Spark and SAM 3.1:

```
LLAMA_API_KEY=your-meta-model-api-key
```

Check the install (no key or network needed):

```bash
.venv/bin/python -m unittest discover tests
```

### 2. The simulator: one command

```bash
.venv/bin/python sim/server.py
```

Then open one of these in a browser:

- **http://127.0.0.1:8765/closer**: pick a photo, type a question, press **Ask by text**. On the left is a simulated
  phone that only sends texts; in the middle the photo that never leaves it, with every close-up Muse asked for; on the
  right, what Muse saw each round. Underneath is every text that crossed the network.

  ![The simulator answering "Two warning lights came on..." with three close-ups](docs/screenshots/closer.png)

- **http://127.0.0.1:8765/compare**: the same question three ways (the photo itself, WebP squeezed to MuZip's size,
  MuZip), from saved runs. Pick a photo along the top.

  ![The three-way comparison](docs/screenshots/compare.png)

- **http://127.0.0.1:8765/demo**: four scenes in one page; press → to step through. **/group** is a simulated
  WhatsApp group: one neighbour shares a photo, the others each ask about it.

  ![A simulated WhatsApp group](docs/screenshots/group.png)

### 3. Over WhatsApp, from your phone

WhatsApp messages reach MuZip through Twilio's free WhatsApp sandbox. Twilio forwards each message to a small server on
your computer (the bridge), so the bridge needs a public address: `cloudflared` gives it one for free.

1. **Make a Twilio account** at [twilio.com](https://www.twilio.com/try-twilio) (the free trial is enough). In the
   Console:
   - On the home page, copy the **Account SID** and **Auth Token**.
   - Open **Messaging → Try it out → Send a WhatsApp message**. Note the sandbox's number and its join phrase
     (`join <two words>`).
2. **Add them to `.env`**, with your own WhatsApp number:
   ```
   TWILIO_ACCOUNT_SID=AC...
   TWILIO_AUTH_TOKEN=...
   MY_WHATSAPP=+15551234567
   ```
3. **Join the sandbox:** from WhatsApp on your phone, send the join phrase to the sandbox's number. Do this once for
   every phone that will use it, and again if a phone has been silent for a few days (Twilio drops it).
4. **Install `cloudflared`** (on a Mac: `brew install cloudflared`) and start a tunnel to the bridge's port. Leave it
   running:
   ```bash
   cloudflared tunnel --url http://127.0.0.1:8770
   ```
   It prints an address like `https://some-words.trycloudflare.com`. Add it to `.env`:
   ```
   PUBLIC_URL=https://some-words.trycloudflare.com
   ```
5. **Start the bridge** in another terminal (after `PUBLIC_URL` is set: it checks every message's Twilio signature
   against that address). Leave it running:
   ```bash
   .venv/bin/python sim/whatsapp_server.py
   ```
6. **Point the sandbox at it:** back in Twilio, open the sandbox's **Sandbox settings**, set **When a message comes
   in** to your `PUBLIC_URL` followed by `/whatsapp` (for example `https://some-words.trycloudflare.com/whatsapp`),
   method **POST**, and save.
7. **Try it:** send the sandbox's number a photo with a question ("Which warning lights are these?"). The bridge plays
   the phone's part: it keeps your photo, sends Muse the sketch, crops each close-up Muse asks for, and tells you each
   step. A photo with no question gets the one part that matters, sharp, and a sentence about it. `help` says what it
   can do.

**Every time you restart `cloudflared`** the address changes: repeat steps 4 to 6 (new `PUBLIC_URL`, restart the
bridge, update the sandbox's URL).

### 4. MuZip on a Mac

This keeps the photo on your Mac and sends the sketch and every close-up from your own WhatsApp account, as text,
to the sandbox's number. It needs everything in step 3 running, plus WhatsApp Desktop, signed in.

```bash
bash sim/make_muzip_app.sh
```

Open `out/MuZip.app` once and allow it in **System Settings → Privacy & Security → Accessibility** (it only presses
Return in WhatsApp; re-allow it after every rebuild). Then:

```bash
.venv/bin/python sim/muzip.py
```

Open http://127.0.0.1:8780, drop a photo, type a question, and press **Send to Muse**. **simulated** sends straight to
the bridge instead of through WhatsApp Desktop (the replies still reach your WhatsApp).

![MuZip on a Mac](docs/screenshots/muzip.png)

### 5. MuZip, the Mac app

A native app (SwiftUI, `app/MuZip`) that does the phone's side itself: drop a photo, ask, and it sends the sketch and
every close-up Muse asks for, showing where each one came from (click a box to see what Muse saw), and how many SMS
parts and texts it took. Two toggles under the photo choose **Adaptive detail** and **Colour** for each question.
**Send by**
picks the channel: **SMS** (real texts from your number through Messages, to the MuZip number) or **Simulated**
(straight to the router on this Mac, no texts). It
needs Xcode's command line tools (Swift 6), not Xcode itself.

```bash
app/MuZip/make_app.sh && open app/MuZip/build/MuZip.app
```

Simulated needs only the simulator (`sim/server.py`) running. SMS needs a MuZip number (below), Text Message
Forwarding on your iPhone, and MuZip allowed to control Messages (asked the first time). MuZip reads Muse's replies
from the bridge's log through the simulator, not from Messages (that would need Full Disk Access).
`open -a "$PWD/app/MuZip/build/MuZip.app" --stdout log.txt --args --ask photo.jpg "question" --channel sms` asks at
launch and prints every step.

#### Setting up a MuZip number (Twilio SMS)

A US number only delivers texts once it is registered for A2P 10DLC, which takes a few days to approve. This is the
path that worked for a personal, invite-only number:

1. **Upgrade the Twilio account** (a trial can't send to US numbers; error 30034) and **buy a local number** with SMS:
   Console → **Phone Numbers → Buy a number**.
2. **Register a Sole Proprietor brand and campaign:** Console → **Messaging → Regulatory compliance → Onboarding**
   ([Twilio's guide](https://www.twilio.com/docs/messaging/compliance/a2p-10dlc)). The campaign asks for a description,
   sample messages, how people opt in, and the opt-in, opt-out and help replies. MuZip only answers people who text it
   first, so "the number never texts first" is the honest answer; MuZip's replies start "MuZip: " and the first reply to
   a question ends "Reply STOP to opt out." Terms and privacy pages are required: `docs/terms/` and `docs/privacy/`
   (served by GitHub Pages) are the ones MuZip registered with; change the name and email to yours.
3. **Add the number to the campaign's Messaging Service** once it is approved (Messaging → Services → the service →
   Sender Pool). Twilio answers STOP, HELP and START itself; its Opt-Out Management page can use your registered
   wording instead.
4. **Add it to `.env`** with the account's keys (step 3 above): `SMS_FROM=+1...` (`SMS_FROM` stays out of git; the
   apps read it through the simulator's `/api/phone/config`).
5. **Point the number at the bridge:** the number's **Messaging configuration → A message comes in** →
   `PUBLIC_URL` + `/sms`, method POST. The tunnel from step 3 serves both `/whatsapp` and `/sms`; **every time
   `cloudflared` restarts** its address changes, so update `PUBLIC_URL`, restart the bridge and update this URL.
6. **Test it:** text the number a plain question from your phone ("What's the capital of France?"); the answer should
   come back in a few seconds. Then ask with a photo from the Mac app.

Costs: each SMS part (153 characters) is billed, both ways. A question with a photo takes about 40-160 parts
(`evals/bench/RESULTS.md`), and an A2P campaign has a small monthly fee.

### 6. MuZip on iPhone

`app/MuZipPhone.swiftpm` is the iPhone app: take a photo with the camera (or pick one), ask, and it runs the same loop
with the same Swift core as the Mac app, with the same **Adaptive detail** and **Colour** toggles. Open the folder in Xcode, choose your iPhone and press Run (the first time:
`sudo xcodebuild -license` once, your Apple ID under Xcode → Settings → Accounts, Developer Mode on the iPhone).

iOS lets no app send or read texts by itself, so **SMS** goes through two Shortcuts you make once (the app's Settings
spell them out): "MuZip Send" splits what MuZip hands it at `~~~` lines and sends each text to the MuZip number, and a
Message automation (sender: the MuZip number, run immediately) opens `muzip://reply?text=` with the text, which
MuZip answers with the next close-ups. **Simulated** sends straight to the simulator on your Mac, started with
`SIM_HOST=0.0.0.0 .venv/bin/python sim/server.py` and reached at `http://<your Mac's name>.local:8765`.

### If something doesn't work

- **No reply on WhatsApp:** look at the bridge's terminal. Nothing there means Twilio isn't reaching it: check the
  sandbox's URL ends in `/whatsapp` and matches the current tunnel. `bad signature` means `PUBLIC_URL` doesn't match
  the tunnel's address: fix it and restart the bridge.
- **Twilio says the number isn't in the sandbox:** send the join phrase again.
- **Muse doesn't answer** (in the simulator or on WhatsApp): check `LLAMA_API_KEY`. Optional settings:
  `LLM_BASE_URL` (default `https://api.meta.ai/v1`), `LLM_MODEL` (default `muse-spark-1.3`).
- **MuZip types the message but doesn't send it:** re-allow `out/MuZip.app` under Accessibility.

### For developers

GitHub Actions runs the offline tests on every push ([`.github/workflows/tests.yml`](.github/workflows/tests.yml): Python 3.12,
`pip install -r requirements.txt`, `python -m unittest discover tests`; no API key needed).

The loop's own eval, after any change to it (12 questions x 3 runs in parallel, about 2 minutes, compared with a saved
baseline):

```bash
.venv/bin/python evals/loop/run.py
```

The three-way comparison behind `/compare` (slow; it asks every question five times each way):

```bash
.venv/bin/python evals/kit/three_ways.py
```

## Code

| Area | Files |
| --- | --- |
| The loop | `evac/closer.py` (what Muse sees, decides and asks for), `evac/sam.py` (SAM 3.1) |
| Codes | `evac/codes.py` (photos and close-ups as text: `P`, `Z`, `ZOOM … C H`, `RESEND`), `evac/smsimage.py` (the sketch) |
| Router and store | `evac/router.py` (codes first, then the loop, else a plain answer), `evac/store.py` (every photo, close-up and message, in SQLite) |
| WhatsApp | `evac/whatsapp.py`, `sim/whatsapp_server.py`, `sim/muzip.py`, `sim/make_muzip_app.sh`, `sim/wa_phone.py` |
| SMS | `evac/sms.py` (texts to the MuZip number, on the same bridge at `/sms`) |
| The apps | `app/MuZip/` (Swift: `MuZipCore` is the codes, the sketch and close-ups, and one question's loop; `MuZip` is the Mac app; `muzip-cli` checks the core against Python), `app/MuZipPhone.swiftpm` (the iPhone app, on the same core) |
| Simulator | `sim/server.py`, `sim/closer.html`, `sim/compare.html`, `sim/closer_demo.py`, `sim/phones.py` |
| Evals | `evals/bench/` (V* Bench, HR-Bench 4K, TextVQA: accuracy against bytes), `evals/kit/three_ways.py` (three ways), `evals/loop/` (the loop's eval), `evals/kit/webp_vs_normal.py` (sizes), `evals/closer/` (SAM on small pictures) |

[HOW_IT_WORKS.md](HOW_IT_WORKS.md) has the details with real runs.

**The demo:** `.venv/bin/python sim/server.py`, then http://127.0.0.1:8765/demo: four scenes (three
ways, look closer, a simulated WhatsApp group with Muse in it, a drone), live with the models. See
[demo/README.md](demo/README.md) and the voice-over in [demo/SCRIPT.md](demo/SCRIPT.md). The video itself is rendered
from pages in `sim/video/` with `demo/video/render.py` (see HOW_IT_WORKS.md).

**Branches:** `main` is MuZip, with the demo and the video's pages. `full-prototype` keeps everything this started as: text maps for emergency alerts, walking
directions, weather radar, photo drawings, an offline kit page and a neighbourhood hub.

## Limits

- **Dense small text in big photos** is the weak spot: on a timetable or a price tag across an aisle, MuZip runs out of texts before it can read it.
- **WhatsApp through Twilio's sandbox** is the live channel. SMS is built (the bridge and the Mac app) but Twilio only
  delivers replies from a US number once it is registered for A2P 10DLC.
- **Muse aims the first close-up from context alone,** because SAM can't find small things in the sketch.
- **The test set is small:** nine questions in the comparison, twelve in the loop's eval, half on generated photos.

## What's next

1. **Measure it on public benchmarks.** Started: on V\* Bench (dev half) MuZip was right 42% of the time at a median
   9 KB as it ships and 72% at 22 KB with 256 px close-ups, against 51% for WebP at 29 KB and 92% for the photo sent
   whole (`evals/bench/RESULTS.md`). Next, VizWiz and the test halves. Accuracy against bytes, beside JPEG, WebP and the full photo:
   [VizWiz](https://vizwiz.org/) (phone photos taken by blind and low-vision people, with the questions they asked),
   [V\* Bench](https://github.com/penghao-wu/vstar) and HR-Bench (one small detail in a high-resolution photo),
   TextVQA (signs and labels). A curve instead of picked examples.
2. **Teach Muse to look.** Today the looking is Muse Spark following prompt rules, each one fixing a failure we
   measured. Next, fine-tune Muse Spark Open's weights with reinforcement learning: reward a right, sure answer and
   take away for every text asked for, with Muse Spark judging answers against the benchmarks' references and SAM 3.1
   still outlining what it asks to see. The model learns how little it needs to see.
3. **Live video.** A search-and-rescue drone over a radio link of a few kilobits a second sends a sketch a second;
   Muse sees an orange shape on a hillside and asks for that patch: a person or a tarp? SAM 3.1 tracks the shape from
   frame to frame, so the next look costs only what changed. The same for a trail camera ("a wolf or a dog?").
4. **Links where a photo can't go.** The same loop over a different transport: a hiker with no signal asks "is this
   poison ivy?" through satellite texting (an iPhone's Messages via satellite, or a Garmin inReach at about 160
   characters a message); a flood volunteer on a [Meshtastic](https://meshtastic.org/) LoRa mesh, a couple of hundred
   bytes a packet, asks "which of these roads is under water?". Every code already fits in plain SMS characters.

## Licence

The code is MIT ([LICENSE](LICENSE)). The sample photos in `sim/samples/real/` keep their own licences, listed in
[CREDITS.md](sim/samples/real/CREDITS.md). Muse Spark and SAM 3.1 are used through the Meta Model API under Meta's
terms; SAM's responses are parsed only with Meta's `meta-sam-parser`.
