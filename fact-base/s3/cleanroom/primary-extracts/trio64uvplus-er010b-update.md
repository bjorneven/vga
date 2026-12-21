# S3 data book update ER010-B, items 1 and 4 (extract)

Source: S3 Trio64UV+ UMA Graphics/Video Accelerator, DB024-A, March 1996, with the update
ER010-B (May 1996), the last page of
[`datasheets/s3/pdf/DB024-A_Trio64UV+_UMA_Graphics_Video_Accelerator_Mar1996.pdf`](../../../../datasheets/s3/pdf/DB024-A_Trio64UV+_UMA_Graphics_Video_Accelerator_Mar1996.pdf)
("S3 Trio64UV+ Data Book Update"). Items 1 and 4 correct pages of the Trio64V+ data book
(DB018-A), so they hold for the Trio64V+ and the chips that inherit its registers. Used for
[`fact-base/s3/chip-rules.md`](../../chip-rules.md) ENG-6 and VP-REG-2 (REG-2 cites item 1 too), and
[`fact-base/s3/cleanroom/spec-a-post.md`](../spec-a-post.md) POST-63.

ASCII transcription (the scan's OCR errors corrected: "Tri064V+" is "Trio64V+", "DOOOH" and
"EOOOH" are D000H and E000H). Prefer the PDF on any conflict. Items 2 and 3 concern the
Trio64UV+ alone and are not quoted.

## Item 1

(page 19-11 of the Trio64V+ data book) The combination of CR66_3 = 1 and CR66_7 = 0 is
illegal and causes a system hang.

## Item 4

(pages 20-17 and 20-18 of the Trio64V+ data book) The power-on default values for the
BEE8H, Indices D and E are given in the data book as D000H and E000H respectively. These
defaults should be given as "Undefined", with a note that these registers must be
initialized appropriately by software before the Graphics Engine is used.

Because writes to these registers are pipelined (see the explanation in the description of
the BEE8H read only register), the "working" copy of each register does not get written
until a Graphics Engine command is issued after a write. This is why the default states of
the "working" registers are undefined immediately after power up, i.e., no command has been
issued to load the reset value. Software must use this two step method to initialize these
registers, paying particular attention to bit 5 of BEE8H, Index E. If this is set
incorrectly, the entire image could be clipped.
