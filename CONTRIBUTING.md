# Contributing

This is a greeting card, finished once the year has begun. Corrections and reports
are welcome all the same.

- **Bug reports:** say which machine and firmware, PAL or NTSC, which settings
  differ from `newyear2027.cfg`, and what you saw; a photo or short video helps.
- **Pull requests:** open an issue first for anything larger; one topic each.
  C for Oscar64 and Python for the tools, in the style of the code around it;
  credit borrowed code in a comment (author, where, what was changed).
- **Test:** `make` and `make look` must work; for changes to what is shown, run
  `tools/u64frames.py` and `tools/u64lines.py` on an Ultimate 64 and give the
  results with the device and firmware.
- **Library:** never change files under `lib/`; that goes to
  [ultimate-uci-oscar64](https://github.com/xahmol/ultimate-uci-oscar64).
- **Describe in the PR:** what and why, how it was tested, compatibility,
  documentation, use of AI.
- **Use of AI:** allowed; say so in the PR and with a `Co-Authored-By` line. You are
  responsible for every line.
- **Licence:** contributions are under the GPL v3, signed off (`git commit -s`,
  [DCO](https://developercertificate.org/)). New sounds, pictures and fonts only with
  a free licence and their source.
- **Wording:** no promises of full compatibility; name what was tested.
