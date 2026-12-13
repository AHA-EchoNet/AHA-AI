# Music Studio 1.0 RC1 — development demo

From a checkout of the prototype branch, run:

```sh
python3 -m http.server 8000
```

Open http://localhost:8000/prototypes/action-engine/music-demo.html in a browser. No build or API key is needed. Use an HTTP server rather than opening the HTML directly. No deployment has been made; the repository branch itself may be public.

The demo uses the real action engine, language interpreter, music studio and gateway. Three synthesized percussion sounds use Web Audio. It is not a full DAW, does not contain recorded samples, does not save projects across reloads, and does not use a trained language model.

Manual acceptance (not yet verified): start and stop audio on desktop and iPad; select a template; enter "Sett tempoet til 130 BPM"; verify preview does not alter the active project; apply and hear tempo change; undo; try "Demp basstrommen med 3 dB"; verify the gain readout and audio; enter "Sett basstrommen på trinn 1, 7"; compare rhythm before and after; reject a preview; test invalid command; check touch and keyboard access. Browser/audio playback remains unverified.

Run the complete native test suite with Node 22:

```sh
node --test prototypes/action-engine/*.test.mjs
```

The ten new end-to-end checks were run against fetched module source in an isolated JavaScript runtime with a JSON clone shim. The native Node suite and browser gate remain required.
