# Sarum Schola

The psalms sung to the Gregorian psalm tones: in English from the 1662 Book of Common Prayer (Coverdale),
or in Latin from the Vulgate (the Gallican psalter of the Roman Breviary).
Every verse is set out in square notation; press play (or tap a verse) and it sings along,
lighting up each syllable and note as it goes. Psalms are arranged by the prayer book's
thirty-day cycle, with today's Morning and Evening Prayer psalms on the front page.

**Web app:** https://eatonconnor.com/sarumschola/ (on iPhone: Share → Add to Home Screen)
**Android:** [SarumSchola.apk](SarumSchola.apk)

## Building

- `./app/build.sh` builds `SarumSchola.apk` from `app/assets/` (the same page the website uses).
- `./publish_pages.sh` publishes the web app to the `gh-pages` branch.
- `node tests/app_test.js --browser` runs the tests (`--browser` drives headless Chrome).
- `tools/build_samples.py` re-packs the recorded voices into `app/assets/samples/`.
- `tools/build_psalter.py` regenerates `app/assets/psalter.js` (needs `pyphen`).
- `tools/build_vulgate.py` regenerates `app/assets/vulgate.js`, the Latin text, unit by unit alongside the English.

## Sources

- Psalter text: the 1662 Book of Common Prayer, as transcribed by Lynda M. Howell (eskimo.com/~lhowell/bcp1662).
- Latin psalter: the Vulgate text with accents from [Divinum Officium](https://github.com/DivinumOfficium/divinum-officium) (MIT licence), in `tools/sources/vulgate/`.
- Psalm tone formulas: [jgabc](https://github.com/bbloomf/jgabc) by Benjamin Bloomfield (public domain).
- Syllable stresses: the CMU Pronouncing Dictionary (BSD licence).
- Organ (the simpler one) and harp: the Fluid R3 GM soundfont by Frank Wen (CC BY 3.0), via [midi-js-soundfonts](https://github.com/gleitz/midi-js-soundfonts); packed by `tools/build_samples.py`.
- Pipe organ: the Gedackt 8' of the Bureå Funeral Chapel organ (Sweden), from the sample set by Lars Palo ([familjenpalo.se/vpo](https://familjenpalo.se/vpo/)), licensed [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/se/). Samples trimmed, looped, retuned and re-encoded by `tools/build_organ.py`; the derived `samples/pipe_organ.js` is under the same licence.
- Solo tenor and baritone: [VocalSet](https://doi.org/10.5281/zenodo.1442513) (Wilkins, Seetharaman, Wahl & Pardo 2018), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); straight-tone notes retuned, lengthened and levelled by `tools/build_solo.py`.
- Fonts: EB Garamond and Cinzel Decorative (SIL Open Font Licence).
