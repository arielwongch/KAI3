"""Isolated LoCoMo repeated 50% dated-note arm. Run in its own Python process."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "instance/locomo_diagnostic"
NOTES = """
Within the SAME working budget use two sections: DATED EVENTS then CURRENT STATE.
Aim to spend 15% of the working budget on DATED EVENTS. Keep the section compact.
Carry forward earlier dated notes unchanged while relevant. Add distinct milestones,
plans, changes and durations from the new turns. Prefer time-sensitive facts whose
meaning would change without a date. For each note use a single line:
source dialogue ID | speaker | reported date including year | original time phrase | event and status
Use only supported fields. Mark unknowns with ?. Never invent IDs or dates.
Keep relative phrases verbatim with their original reporting date. Never shift them
to a later session. Distinguish when an event happened from when it was reported.
Do not convert a plan to a completed event. Preserve conflicting dates as uncertain.
Use CURRENT STATE for the remaining continuation notes without repeating the list."""


def main():
    import Compaction
    # Benchmark imports the template by value. Install before importing it so
    # run identity, event hashes, repair requests and inspection all agree.
    if "Benchmark" in sys.modules:
        raise RuntimeError("Run as a standalone process")
    Compaction.COMPACTION_PROMPT += NOTES
    import Benchmark
    assert Benchmark.COMPACTION_PROMPT == Compaction.COMPACTION_PROMPT
    target = str(OUT / "dated.json")
    args = ["--dataset", str(OUT / "dataset.json"), "--output", target]
    if sys.argv[1:] == ["--resume"]:
        args += ["--resume", target]
    elif sys.argv[1:] == ["--check"]:
        prompt, _, goal = Compaction.build_compaction_request(
            "test", target_tokens=3200, acceptance_limit=3520)
        assert goal == 1440 and NOTES in prompt
        print(Compaction.digest(Compaction.COMPACTION_PROMPT), goal)
        return
    elif sys.argv[1:]:
        raise SystemExit("Expected --check, --resume or no arguments")
    else:
        args += ["--modules", "compaction", "--compaction-mode", "repeated",
                 "--retain-percent", "50", "--compaction-trigger-tokens", "6400",
                 "--memory-context-tokens", "8000", "--all-conversations", "--question-limit", "20"]
    sys.argv[1:] = args
    Benchmark.main()


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    main()
