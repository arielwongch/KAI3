"""Separate A26 assistant challenge, never pooled into the main comparison."""
from experiments.transfer.FreshUserTransfer import build, cohort, DEST, OUT, a5, ce, gi, lm, lp
from experiments.transfer.FreshUserAudit import audit, summarize, write


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    keys = manifest["assistant_reserve"]
    rows, clues = [], []
    for i, key in enumerate(keys):
        path = OUT / f"assistant-{key}.json"
        digest = lm.sha([manifest, key, tok.identity, limit])
        if not path.exists():
            data = build(cases[key], tok, model, limit, encoder)
            lp.save(path, dict(identity=digest, limit=limit, **data))
        data = lp.read(path)
        assert data["identity"] == digest
        batch, trace = audit(cases[key], data, tok)
        rows.extend(batch)
        clues.extend(trace)
        print(i+1, key, flush=True)
    summary = [summarize(rows, "assistant_reserve", mode) for mode in ["prior"] + manifest["arms"]]
    write("assistant-reserve.csv", rows)
    write("assistant-clues.csv", clues)
    write("assistant-summary.csv", summary)


if __name__ == "__main__":
    main()
