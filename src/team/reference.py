"""Original Krish and Anurag control. No writes to historical results."""

from pathlib import Path

from src.security import unseen

if __name__ == "__main__":
    unseen.D = Path("results/team")
    unseen.main()
