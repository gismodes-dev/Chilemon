Objective: make the dashboard Audio sliders really control TX/RX volume without opening Windows settings, preserving the working companion audio pipeline.
Branch: feat/dashboard-volume-control. Delivery strategy: work-unit commits, merge to develop then main. Runner: `python -m pytest tests/ -q` and `node tests/js/<file>.test.js`.

## Specs

S1. User's report, verbatim: "me di cuenta ayer que no salia mi audio despues de que lo corregimos, y descubri que el volumen del microfono estaba en cero en la configuracion de windows, apesar que yo habia subido el volumen en el boton de audio que tiene chilemon, seria bueno investigar si ese boton esta operativo o solo esta ahi y no funciona". Diagnosis (verified): `setupAudioSettings()` calls `PTTWidget.setRxGain`/`setTxGain`, which do not exist; sliders change labels and localStorage but not audio.

S2. User's requirement, verbatim: "lo que me interesa es que se puedan controlar los volumenets desde ahi, para no tener que estar buscando al configuracion de windows, es posible?". Acceptance: moving the TX slider changes real microphone level and moving RX changes real playback level, with no need to open Windows Sound settings.

S3. User's constraint, verbatim: "cuidando el codigo actual que ya funciona". Acceptance: the existing 20 ms capture/playback path, auto mic probing, jitter buffer, PTT gating and IAX2 session are unchanged when gains are at their current default (100%). Changes are additive and guarded; no rewrite of the working pipeline.

S4. Constant versioning rule from the previous feature: every release bumps `APP_VERSION` in `config/app.php` only.

## Tasks

- T1 (S1-S3, inline, DONE): companion adds optional gain/volume support — additive WS `volume` message, guarded gain in callbacks, optional Windows endpoint control. Commit `488d322`. Evidence: `python -m pytest tests/companion/volume_control_test.py -q` → `7 passed`.
- T2 (S1-S3, inline, DONE): `PTTWidget.setRxGain`/`setTxGain` implemented as real WS commands with localStorage replay on connect; `dashboard.js` and its modal untouched. Commit `d396242`. Evidence: `node tests/js/ptt-volume.test.js` → passed.
- T3 (S2-S4, inline, DONE): optional `pycaw` dependency in the dashboard companion installer and PyInstaller build, docs in English/Spanish, version `0.4.4`. Commit `e423720`.
- T4 (S1-S4, inline, DONE): independent verifier probes added as committed regressions. Commit `bbc61ac`. Evidence: `python -m pytest tests/ -q` → `325 passed, 1 skipped`; four JS tests passed; `git diff --check` clean.

## Log

L1: "me di cuenta ayer que no salia mi audio despues de que lo corregimos, y descubri que el volumen del microfono estaba en cero en la configuracion de windows, apesar que yo habia subido el volumen en el boton de audio que tiene chilemon, seria bueno investigar si ese boton esta operativo o solo esta ahi y no funciona"
L2: "lo que me interesa es que se puedan controlar los volumenets desde ahi, para no tener que estar buscando al configuracion de windows, es posible?"
L3: "cuidando el codigo actual que ya funciona"
L4: Diagnosis evidence — VM load of `ptt-widget.js`: `setRxGain=undefined`, `setTxGain=undefined`; only `_pushVolume` exists. Companion captures natively via `sounddevice`; browser cannot change the OS mic level. Software gain cannot amplify an OS-muted (all-zero) input.
L5: Route declared inline — no writer trigger: one coherent behavior with tests and docs, parent writes following this logbook. Native RDD is on; assess each work-unit commit.
L6: RED observed before implementation — `volume_control_test.py` 7 failures (missing `apply_gain`, missing `set_gain`), `ptt-volume.test.js` assertion `setRxGain is missing`.
L7: GREEN design — `apply_gain()` returns the same ndarray at 1.0; input/output callbacks skip it entirely at 1.0 so the established byte path is untouched. `windows_volume.py` is a lazy, never-raising optional module: on any platform without `pycaw`, `set_levels()` returns False and software gain covers 0..2. For levels <=100%, Windows endpoint volume is authoritative; above it, extra gain is applied to PCM samples. `PTTWidget` loads gains from localStorage in the constructor and replays them on every WS open, so a companion started after page load receives them.
L8: Acceptance caveat — OS endpoint control needs the refreshed companion installer (optional `pycaw`); an existing companion without it falls back to software gain, which cannot unmute an OS-muted microphone. The fresh-SD plan already requires re-running the installer because the IAX2 secret changes.
L9: Verification evidence 2026-11-28 — `321 passed, 1 skipped`; three JS tests passed; `git diff --check` clean.
L10: Native review assess over `488d322` with base `8d2a5f7` returned `risk: high`, `review_due: true` because of a `process_boundary` signal in `main.py`; preflight STATUS returned typed unavailable `immutable_review_transport_unsupported` (OpenCode 2.4.1 cannot return completed foreground reviewer Tasks). Mode was NOT disabled. Written result preserved; independent verifier used for named high-risk item 5 (dependency change in installer/build).
L11: Independent verifier (session `ses_ddd3065e8ffeItrNzzV8cEI2x6`) — S1 met (baseline 11/11 probe failures, change 0/11; widget replay RED→GREEN), S3 met (byte path identical at 100%, no non-default deletions, `dashboard.js` untouched, suite 314→321 with 1 skipped and zero regressions), S4 met (only `APP_VERSION` changed 0.4.3→0.4.4). S2 met for the software path; physical OS endpoint change unverified because `pycaw` is not installed locally and no install/network was allowed. No blockers reproduced. Advisory, pre-existing at baseline: non-dict JSON payloads raise `AttributeError` in `ws_server.py:171`. Probe tests supplied by the verifier were added as `tests/companion/volume_contract_probe_test.py` and `tests/js/ptt-volume-replay.test.js`, then run GREEN (4 passed; JS passed). Scratch directories removed by the parent.
L12: Pending human action — on the target Windows PC run the refreshed companion installer (installs optional `pycaw`), move TX 100%→50% and confirm the Windows microphone endpoint level follows; run `install/companion/build.bat` only if the frozen `.exe` path is used. Push/PR remain human decisions.
L13: Merged fast-forward to `develop` and then `main`; both local branches at `bbc61ac`, `origin/main` and `origin/develop` still at `8d2a5f7` (push not authorized). Post-merge spot check on `main`: `325 passed, 1 skipped`, all four JS tests passed, `git diff --check` clean. Only untracked path remains `public/api/log-call.php`, excluded from every commit and check.
