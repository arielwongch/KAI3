"""D2 exploratory wording check. Run after the frozen primary analysis and diagnostic."""
from experiments.reader.LocalController import CACHE, DEST, OPTIONS, MODEL, archive, decide, digest, first_page, followup, local
from experiments.reader.ResponseBias import reversed_question
from experiments.reader.ControllerAudit import compare, read, save, summarize


def main():
    tok = archive.get_provider_tokenizer()
    spec = archive.read(DEST/"freeze.json")
    assert spec["tokenizer"] == tok.identity and spec["options"] == OPTIONS
    assert next(m["digest"] for m in local("tags")["models"] if m["name"] == MODEL) == spec["digest"]
    controls = {(r["key"],r["mode"]):r for r in read(DEST/"fresh-controls.csv")}
    folder = CACHE/"sufficient"
    folder.mkdir(exist_ok=True)
    rows = []
    for n, job in enumerate(followup(), 1):
        key, _, _, base, qa, _, _ = job
        page = first_page(job, tok)
        prior = archive.read(CACHE/"fresh"/(key+".json"))
        assert prior["identity"] == digest([spec, key, qa["question"], base["ids"], page])
        def query(path, payload):
            ident = digest([spec["digest"], payload])
            dest = folder/(key+".json")
            if not dest.exists():
                archive.lp.save(dest, dict(identity=ident, result=local(path, payload)))
            cached = archive.read(dest)
            assert cached["identity"] == ident
            return cached["result"]
        request = decide(qa["question"], page,
                         lambda path, body: reversed_question(path, body, query))
        request["first"] = prior["first"]
        # Use server time so a replay reports original compute time.
        result = archive.read(folder/(key+".json"))["result"]
        request["ms"] = round(result["total_duration"]/1e6, 2)
        rows.extend(compare("LoCoMo-new", key, controls, request))
        if n % 50 == 0:
            print(n,flush=True)
    assert len(rows) == 800
    save("exploratory.csv", [r for r in rows if r["mode"]=="reader"])
    save("exploratory-summary.csv", list(summarize(rows)))


if __name__ == "__main__":
    main()
