# IceBreak – branding

- `logo/icebreak-logo.svg`: hlavní logo (vektor, text převedený na křivky). Dá se přetáhnout do Figmy.
- `logo/export/`: PNG pro Roblox (ikona 512×512, thumbnail 1920×1080, logo s průhledným pozadím).
- Praskliny v ledové kostce mají id `crack-1` … `crack-6`, aby se daly později postupně odkrývat na loading screenu.

Přegenerování:

```
pip install fonttools brotli
cd branding/logo && python3 build_logo.py && python3 make_exports.py
```

Font: Luckiest Guy (Astigmatic), licence Apache 2.0.
