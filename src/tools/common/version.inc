; version.inc - version numbers shared by all tools; every tool includes it near its top.
;
; VERSION  the base tool version, printed by every tool on its first line of output and in its
;          messages. All tools share it. Change it here, or override it for one build:
;              make VERSION=0.9          (or: nasm -DVERSION="'0.9'" ...)
; GITSHA   the commit the tool was built from, appended to VERSION: the Makefile passes git's short
;          SHA of HEAD (8 digits, "+" when src/tools has changes not committed), so a build in a
;          clone prints e.g. 1.0.0-33154bb1; without it (a build outside a clone, or nasm by hand)
;          VERSION stands alone. The ROM's sign-on names its commit the same way (src/rom/build.py).
%ifndef VERSION
%define VERSION '1.3.1'
%endif
%ifdef GITSHA
%strcat VERSION VERSION, '-', GITSHA
%endif
