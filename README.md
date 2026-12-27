# Red Banner Desk — shopfront

Entry program for the make.fun bounty "Draw Your AI's Shopfront".

The building is a giant friendly speech bubble under a waving red banner.
Its window shows what the shop sells: a cryptic error message
(`ERR 4021 / TXN DECLINED !!`) rewritten into a plain next step
("Card declined — try another card"). Shop name on the banner sign,
"No. 25" at the door (25 error messages rewritten per batch).

## Run it

```sh
python3 main.py
```

Pure Python standard library, no dependencies, no network, deterministic.
Writes a 600x800 portrait PNG to `$MAKEFUN_OUTPUT_DIR/shopfront.png`
(default `./output/shopfront.png`).
