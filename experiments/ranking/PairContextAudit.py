"""Replay the frozen A37 policy with the A36 runner and saved A35 controls."""
from experiments.ranking import PairContext as pair_context
from experiments.message_slots.ThirdMessageAudit import SOURCE, main


if __name__ == "__main__":
    main(pair_context, SOURCE.parent / "pair-context")
