# Bench logs from the dirty side

The card runs the dirty side makes on the project's boards, as the cleanroom export carries them
(its `results/`). They come with the boards' own BIOSes, which the clean side never runs or measures
(AGENTS.md "Cleanroom implementation"), so they are the only figures of that kind here.

- [456-M1-STOCK/](456-M1-STOCK/): VIDSPEED 4.0 on each of the seven boards with its own BIOS, on the
  project test machine (AMD K6-2), received 15 December 2026 (cleanroom export 89e28ec, the answer
  to Q-2026-12-15-3). One folder a board: `RUN.txt` (card, memory, BIOS, PC) and the `.SPD` output.
  The memory clock each board's BIOS left is in spec A open question 4,
  [spec-a-post.md](../cleanroom/spec-a-post.md). The baseline for our ROM's speed (issue #423).
