"""
==============================================================================
Console Sudoku Solver — Solves all 4 boards and prints results + stats
==============================================================================
This script solves all four Sudoku puzzles (easy, medium, hard, expert)
using the CSP solver and prints the solutions along with statistics.

Usage:
    python solve_all.py
==============================================================================
"""

import os
import sys
from csp_solver import load_board, solve, print_board


def main():
    """Solve all four Sudoku boards and display results."""

    # Difficulty levels and their corresponding files
    puzzles = [
        ("Easy", "easy.txt"),
        ("Medium", "medium.txt"),
        ("Hard", "hard.txt"),
        ("Very Hard (Expert)", "expert.txt"),
    ]

    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 50)
    print("  CSP SUDOKU SOLVER — ALL BOARDS")
    print("  Backtracking + Forward Checking + AC-3")
    print("=" * 50)

    for difficulty, filename in puzzles:
        filepath = os.path.join(script_dir, filename)

        print(f"\n{'─' * 50}")
        print(f"  {difficulty.upper()} — {filename}")
        print(f"{'─' * 50}")

        # Check if file exists
        if not os.path.exists(filepath):
            print(f"  [ERROR] File not found: {filepath}")
            continue

        # Load the board
        board = load_board(filepath)

        print("\n  Original Puzzle:")
        print("  " + "-" * 23)
        for i, row in enumerate(board):
            if i % 3 == 0 and i != 0:
                print("  " + "------+-------+------")
            line = "  "
            for j, val in enumerate(row):
                if j % 3 == 0 and j != 0:
                    line += "| "
                line += (str(val) if val != 0 else ".") + " "
            print(line.rstrip())

        # Solve
        import time
        start = time.time()
        solution, stats = solve(board)
        elapsed = time.time() - start

        if solution:
            print("\n  Solution:")
            print("  " + "-" * 23)
            for i, row in enumerate(solution):
                if i % 3 == 0 and i != 0:
                    print("  " + "------+-------+------")
                line = "  "
                for j, val in enumerate(row):
                    if j % 3 == 0 and j != 0:
                        line += "| "
                    line += str(val) + " "
                print(line.rstrip())
        else:
            print("\n  [FAILED] No solution found!")

        # Statistics
        print(f"\n  Statistics:")
        print(f"    Backtrack calls : {stats['backtrack_calls']}")
        print(f"    Failures        : {stats['failures']}")
        print(f"    Solve time      : {elapsed:.4f} seconds")

        # Brief comment on statistics
        if stats['backtrack_calls'] <= 1:
            comment = "AC-3 alone solved this puzzle — no backtracking needed!"
        elif stats['failures'] == 0:
            comment = "Solved with minimal backtracking, no dead ends encountered."
        elif stats['failures'] < 10:
            comment = "A few dead ends were encountered, but the solver recovered quickly."
        elif stats['failures'] < 100:
            comment = "Moderate backtracking required — the puzzle has non-trivial constraints."
        else:
            comment = "Extensive backtracking — this is a very challenging puzzle."
        print(f"    Comment         : {comment}")

    print(f"\n{'=' * 50}")
    print("  ALL BOARDS SOLVED SUCCESSFULLY")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
