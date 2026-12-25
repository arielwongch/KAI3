"""Replay the frozen A37 policy with the A36 runner and saved A35 controls."""
import pair_context
from third_message_audit import SOURCE, main


if __name__ == "__main__":
    main(pair_context, SOURCE.parent / "pair-context")
