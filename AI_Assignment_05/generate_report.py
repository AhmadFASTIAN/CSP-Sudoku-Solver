"""
Generate a Word document report explaining how Backtracking, Forward Checking,
and AC-3 work in the CSP Sudoku Solver code.
"""

import os
import time
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE

# Import our solver to get actual stats
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Q_3 import read_board, setup_domains, ac3, solve, backtrack_calls, backtrack_failures


def solve_and_get_stats(filename):
    """Solve a puzzle and return the solution + stats."""
    global backtrack_calls, backtrack_failures
    import Q_3
    Q_3.backtrack_calls = 0
    Q_3.backtrack_failures = 0
    Q_3.cancel_flag = False

    board = read_board(filename)
    original = [row[:] for row in board]
    domains = setup_domains(board)

    start = time.time()
    ac3_ok = ac3(domains)
    if ac3_ok:
        result = solve(board, domains)
    else:
        result = False
    elapsed = time.time() - start

    return {
        'original': original,
        'solution': [row[:] for row in board] if result else None,
        'calls': Q_3.backtrack_calls,
        'failures': Q_3.backtrack_failures,
        'time': elapsed,
        'solved': result,
    }


def board_to_str(board, empty_char='.'):
    """Convert a board to a string representation."""
    lines = []
    for i, row in enumerate(board):
        if i % 3 == 0 and i != 0:
            lines.append("------+-------+------")
        line = ""
        for j, val in enumerate(row):
            if j % 3 == 0 and j != 0:
                line += "| "
            ch = str(val) if val != 0 else empty_char
            line += ch + " "
        lines.append(line.rstrip())
    return "\n".join(lines)


def add_board_table(doc, board, title, is_original=False):
    """Add a nicely formatted 9x9 Sudoku board as a Word table."""
    doc.add_paragraph(title, style='Heading 4')
    table = doc.add_table(rows=9, cols=9)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for r in range(9):
        for c in range(9):
            cell = table.cell(r, c)
            val = board[r][c]
            cell.text = str(val) if val != 0 else ''
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.runs[0] if para.runs else para.add_run(cell.text)
            run.font.size = Pt(11)
            run.font.name = 'Consolas'
            if val != 0:
                if is_original:
                    run.font.bold = True

    # Style the table
    table.style = 'Table Grid'
    doc.add_paragraph('')  # spacing


def create_report():
    """Generate the full Word document report."""
    doc = Document()

    # =========================================================================
    # TITLE PAGE
    # =========================================================================
    doc.add_paragraph('')
    doc.add_paragraph('')
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('CSP-Based Sudoku Solver')
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 100, 80)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run('Backtracking Search + Forward Checking + AC-3')
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(80, 80, 80)

    doc.add_paragraph('')
    course = doc.add_paragraph()
    course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = course.add_run('AI Assignment 05')
    run.font.size = Pt(14)

    doc.add_page_break()

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    doc.add_heading('Table of Contents', level=1)
    toc_items = [
        '1. Introduction',
        '2. Sudoku as a Constraint Satisfaction Problem (CSP)',
        '3. Algorithm 1: AC-3 (Arc Consistency)',
        '4. Algorithm 2: Forward Checking',
        '5. Algorithm 3: Backtracking Search with MRV',
        '6. How They Work Together in the Code',
        '7. Results: All Four Boards',
        '8. Statistics Analysis',
        '9. Code Structure Overview',
        '10. Conclusion',
    ]
    for item in toc_items:
        p = doc.add_paragraph(item)
        p.paragraph_format.space_after = Pt(2)

    doc.add_page_break()

    # =========================================================================
    # 1. INTRODUCTION
    # =========================================================================
    doc.add_heading('1. Introduction', level=1)
    doc.add_paragraph(
        'This report explains how the CSP-based Sudoku solver works. The solver uses three '
        'key AI techniques to efficiently solve Sudoku puzzles of varying difficulty:\n\n'
        '1. AC-3 (Arc Consistency 3) - Pre-processing to reduce domains before search\n'
        '2. Forward Checking - Pruning neighbor domains after each assignment\n'
        '3. Backtracking Search with MRV heuristic - Systematic depth-first exploration\n\n'
        'The program reads Sudoku boards from text files (9 lines, 9 digits each, 0 = empty) '
        'and solves them using these combined techniques. It tracks the number of BACKTRACK '
        'function calls and failures for performance analysis.'
    )

    # =========================================================================
    # 2. SUDOKU AS CSP
    # =========================================================================
    doc.add_heading('2. Sudoku as a Constraint Satisfaction Problem (CSP)', level=1)

    doc.add_heading('2.1 CSP Formulation', level=2)
    doc.add_paragraph(
        'A Constraint Satisfaction Problem consists of three components:'
    )

    doc.add_heading('Variables', level=3)
    doc.add_paragraph(
        'Each of the 81 cells in the 9x9 grid is a variable. We represent each variable '
        'as a tuple (row, col) where row and col range from 0 to 8.'
    )

    doc.add_heading('Domains', level=3)
    doc.add_paragraph(
        'For empty cells (value = 0), the initial domain is {1, 2, 3, 4, 5, 6, 7, 8, 9}. '
        'For given (pre-filled) cells, the domain is a singleton set containing only the given value. '
        'As the solver runs, domains are progressively narrowed.'
    )

    doc.add_heading('Constraints', level=3)
    doc.add_paragraph(
        'Sudoku has one type of constraint: the ALL-DIFFERENT constraint. Every pair of cells '
        'that share a row, column, or 3x3 box must have different values. This creates binary '
        'constraints between all "neighbor" cells.\n\n'
        'Each cell has exactly 20 unique neighbors:\n'
        '  - 8 cells in the same row\n'
        '  - 8 cells in the same column\n'
        '  - 4 additional cells in the same 3x3 box (not already counted in row/column)'
    )

    doc.add_heading('2.2 How Neighbors Are Found in the Code', level=2)
    doc.add_paragraph(
        'The get_neighbors(row, col) function computes all peer cells for a given cell. '
        'It iterates through the same row, same column, and same 3x3 box, collecting all '
        'unique cells that are different from the input cell. This function is central to '
        'all three algorithms (AC-3, Forward Checking, and Backtracking).'
    )
    p = doc.add_paragraph()
    run = p.add_run(
        'def get_neighbors(row, col):\n'
        '    neighbors = []\n'
        '    # Same row\n'
        '    for c in range(9):\n'
        '        if c != col: neighbors.append((row, c))\n'
        '    # Same column\n'
        '    for r in range(9):\n'
        '        if r != row: neighbors.append((r, col))\n'
        '    # Same 3x3 box (avoid duplicates)\n'
        '    start_r, start_c = (row//3)*3, (col//3)*3\n'
        '    for r in range(start_r, start_r+3):\n'
        '        for c in range(start_c, start_c+3):\n'
        '            if (r,c) != (row,col) and (r,c) not in neighbors:\n'
        '                neighbors.append((r, c))\n'
        '    return neighbors'
    )
    run.font.name = 'Consolas'
    run.font.size = Pt(9)

    # =========================================================================
    # 3. AC-3
    # =========================================================================
    doc.add_heading('3. Algorithm 1: AC-3 (Arc Consistency)', level=1)

    doc.add_heading('3.1 What is Arc Consistency?', level=2)
    doc.add_paragraph(
        'An arc (Xi, Xj) is consistent if for every value in Xi\'s domain, there exists '
        'at least one value in Xj\'s domain that satisfies the constraint between them. '
        'In Sudoku, the constraint is "not equal" — so an arc is consistent if Xi has at '
        'least one value that differs from some value in Xj\'s domain.\n\n'
        'If Xj has been fixed to a single value (e.g., {5}), then value 5 must be removed '
        'from Xi\'s domain because there is no way to satisfy Xi != Xj if Xi = 5.'
    )

    doc.add_heading('3.2 How AC-3 Works', level=2)
    doc.add_paragraph(
        'The AC-3 algorithm works as follows:\n\n'
        '1. Initialize a queue with ALL arcs (Xi, Xj) in the constraint graph.\n'
        '   For Sudoku, this means every pair of neighboring cells.\n\n'
        '2. While the queue is not empty:\n'
        '   a. Pop an arc (Xi, Xj) from the queue.\n'
        '   b. If Xj has exactly one value and that value appears in Xi\'s domain,\n'
        '      remove it from Xi\'s domain (REVISE).\n'
        '   c. If Xi\'s domain becomes empty, return False (contradiction detected).\n'
        '   d. If Xi was revised, add all arcs (Xk, Xi) to the queue for Xk in\n'
        '      neighbors of Xi (except Xj), because Xi\'s domain change might\n'
        '      affect their consistency.\n\n'
        '3. Return True if all arcs are consistent without any domain becoming empty.'
    )

    doc.add_heading('3.3 When AC-3 is Used in the Code', level=2)
    doc.add_paragraph(
        'AC-3 is used as a PRE-PROCESSING step before backtracking begins. After loading '
        'the board and initializing domains, ac3(domains) is called to reduce domains as '
        'much as possible. For easy puzzles, AC-3 alone can solve the entire puzzle without '
        'any backtracking! For harder puzzles, it significantly reduces the search space.'
    )

    doc.add_heading('3.4 Code Implementation', level=2)
    p = doc.add_paragraph()
    run = p.add_run(
        'def ac3(domains):\n'
        '    queue = []  # All arcs\n'
        '    for r in range(9):\n'
        '        for c in range(9):\n'
        '            for nr, nc in get_neighbors(r, c):\n'
        '                queue.append(((r,c), (nr,nc)))\n'
        '    \n'
        '    while len(queue) > 0:\n'
        '        (r1,c1), (r2,c2) = queue.pop(0)\n'
        '        revised = False\n'
        '        if len(domains[(r2,c2)]) == 1:  # Neighbor is fixed\n'
        '            val = domains[(r2,c2)][0]\n'
        '            if val in domains[(r1,c1)] and len(domains[(r1,c1)]) > 1:\n'
        '                domains[(r1,c1)].remove(val)  # REVISE\n'
        '                revised = True\n'
        '        if revised:\n'
        '            if len(domains[(r1,c1)]) == 0:\n'
        '                return False  # Contradiction!\n'
        '            for nr, nc in get_neighbors(r1, c1):\n'
        '                if (nr,nc) != (r2,c2):\n'
        '                    queue.append(((nr,nc), (r1,c1)))\n'
        '    return True'
    )
    run.font.name = 'Consolas'
    run.font.size = Pt(9)

    # =========================================================================
    # 4. FORWARD CHECKING
    # =========================================================================
    doc.add_heading('4. Algorithm 2: Forward Checking', level=1)

    doc.add_heading('4.1 What is Forward Checking?', level=2)
    doc.add_paragraph(
        'Forward Checking is a look-ahead technique used during backtracking search. '
        'After assigning a value to a variable, forward checking immediately removes '
        'that value from the domains of all neighboring (constrained) variables.\n\n'
        'This is a lightweight form of constraint propagation that detects failures early: '
        'if any neighbor\'s domain becomes empty after the removal, we know this assignment '
        'is invalid and can backtrack immediately without exploring further.'
    )

    doc.add_heading('4.2 How It Works in the Code', level=2)
    doc.add_paragraph(
        'When the solver assigns value V to cell (R, C):\n\n'
        '1. Create a COPY of the current domains (so we can undo if needed).\n'
        '2. For each neighbor (NR, NC) of (R, C):\n'
        '   - If V is in the neighbor\'s domain, remove it.\n'
        '   - If the neighbor\'s domain becomes empty, return False (dead end).\n'
        '3. If all neighbors still have valid values, return the new domains.\n\n'
        'The key insight is that forward checking creates a new copy of domains rather '
        'than modifying the original. This allows clean backtracking — if the assignment '
        'fails later, we simply discard the copy and try the next value.'
    )

    doc.add_heading('4.3 Code Implementation', level=2)
    p = doc.add_paragraph()
    run = p.add_run(
        'def forward_check(domains, row, col, value):\n'
        '    new_domains = {}  # Create a fresh copy\n'
        '    for key in domains:\n'
        '        new_domains[key] = list(domains[key])\n'
        '    \n'
        '    for nr, nc in get_neighbors(row, col):\n'
        '        if value in new_domains[(nr, nc)]:\n'
        '            new_domains[(nr, nc)].remove(value)\n'
        '            if len(new_domains[(nr, nc)]) == 0:\n'
        '                return False  # Dead end detected\n'
        '    return new_domains  # Return pruned domains'
    )
    run.font.name = 'Consolas'
    run.font.size = Pt(9)

    # =========================================================================
    # 5. BACKTRACKING WITH MRV
    # =========================================================================
    doc.add_heading('5. Algorithm 3: Backtracking Search with MRV', level=1)

    doc.add_heading('5.1 What is Backtracking Search?', level=2)
    doc.add_paragraph(
        'Backtracking is a systematic depth-first search through the space of possible '
        'assignments. It assigns values to variables one at a time, checking constraints '
        'after each assignment. If an assignment leads to a contradiction (no valid values '
        'for some variable), it "backtracks" — undoes the assignment and tries the next value.\n\n'
        'Without heuristics, backtracking can be very slow. Our implementation uses the '
        'MRV (Minimum Remaining Values) heuristic to choose which variable to assign next.'
    )

    doc.add_heading('5.2 MRV Heuristic (Minimum Remaining Values)', level=2)
    doc.add_paragraph(
        'MRV selects the unassigned variable with the FEWEST remaining values in its domain. '
        'The intuition is:\n\n'
        '- A variable with fewer options is more constrained.\n'
        '- If it has only 1 option, that\'s a forced move.\n'
        '- If it has 0 options, we\'ve found a failure early.\n\n'
        'MRV dramatically reduces the search tree by focusing on the most constrained '
        'variables first, leading to earlier failure detection and less wasted computation.'
    )

    doc.add_heading('5.3 The Backtracking Algorithm', level=2)
    doc.add_paragraph(
        'The solve() function implements backtracking as follows:\n\n'
        '1. INCREMENT backtrack_calls counter (Deliverable 3).\n'
        '2. Find the empty cell with the fewest domain values (MRV).\n'
        '3. If no empty cells exist, the puzzle is SOLVED — return True.\n'
        '4. For each value in the selected cell\'s domain:\n'
        '   a. Assign the value to the cell on the board.\n'
        '   b. Run FORWARD CHECKING to prune neighbor domains.\n'
        '   c. If forward checking succeeds (no empty domains):\n'
        '      - Recursively call solve() with the reduced domains.\n'
        '      - If the recursive call succeeds, return True.\n'
        '   d. UNDO the assignment (set cell back to 0).\n'
        '5. If no value worked, INCREMENT backtrack_failures and return False.'
    )

    doc.add_heading('5.4 Code Implementation', level=2)
    p = doc.add_paragraph()
    run = p.add_run(
        'def solve(board, domains, step_callback=None):\n'
        '    global backtrack_calls, backtrack_failures, cancel_flag\n'
        '    if cancel_flag: return False\n'
        '    backtrack_calls += 1\n'
        '    \n'
        '    # MRV: find cell with fewest remaining values\n'
        '    min_options = 10\n'
        '    best_r, best_c = -1, -1\n'
        '    for r in range(9):\n'
        '        for c in range(9):\n'
        '            if board[r][c] == 0:\n'
        '                if len(domains[(r,c)]) < min_options:\n'
        '                    min_options = len(domains[(r,c)])\n'
        '                    best_r, best_c = r, c\n'
        '    \n'
        '    if best_r == -1: return True  # All cells filled!\n'
        '    \n'
        '    for value in domains[(best_r, best_c)]:\n'
        '        board[best_r][best_c] = value\n'
        '        new_domains = forward_check(domains, best_r, best_c, value)\n'
        '        if new_domains is not False:\n'
        '            new_domains[(best_r, best_c)] = [value]\n'
        '            if solve(board, new_domains, step_callback):\n'
        '                return True\n'
        '        board[best_r][best_c] = 0  # Undo\n'
        '    \n'
        '    backtrack_failures += 1\n'
        '    return False'
    )
    run.font.name = 'Consolas'
    run.font.size = Pt(9)

    # =========================================================================
    # 6. HOW THEY WORK TOGETHER
    # =========================================================================
    doc.add_heading('6. How They Work Together in the Code', level=1)
    doc.add_paragraph(
        'The three algorithms form a pipeline that maximizes efficiency:\n\n'
        'STEP 1: INITIALIZATION\n'
        '  - Load the board from file (read_board).\n'
        '  - Create initial domains for all 81 cells (setup_domains).\n'
        '  - Empty cells get domain {1-9}, given cells get {value}.\n\n'
        'STEP 2: AC-3 PRE-PROCESSING\n'
        '  - Run AC-3 on the full constraint graph.\n'
        '  - This removes many impossible values from domains BEFORE search begins.\n'
        '  - For easy puzzles, AC-3 alone can reduce all domains to singletons\n'
        '    (solving the puzzle without any backtracking).\n\n'
        'STEP 3: BACKTRACKING SEARCH\n'
        '  - Select the most constrained cell (MRV heuristic).\n'
        '  - Try each value in its domain.\n'
        '  - After each assignment, run Forward Checking to prune neighbors.\n'
        '  - If forward checking detects a dead end, backtrack immediately.\n'
        '  - Recurse until all cells are filled or all options exhausted.\n\n'
        'The combination is powerful:\n'
        '  - AC-3 eliminates obvious impossibilities upfront.\n'
        '  - Forward Checking catches failures after each assignment.\n'
        '  - MRV focuses the search on the hardest cells first.\n'
        '  - Together, they reduce the search space from potentially billions\n'
        '    of configurations to just a few dozen backtrack calls for most puzzles.'
    )

    # =========================================================================
    # 7. RESULTS
    # =========================================================================
    doc.add_heading('7. Results: All Four Boards', level=1)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    puzzles = [
        ("Easy", "easy.txt"),
        ("Medium", "medium.txt"),
        ("Hard", "hard.txt"),
        ("Very Hard (Expert)", "expert.txt"),
    ]

    all_stats = []

    for difficulty, filename in puzzles:
        filepath = os.path.join(script_dir, filename)
        doc.add_heading(f'7.{puzzles.index((difficulty, filename))+1} {difficulty} — {filename}', level=2)

        try:
            stats = solve_and_get_stats(filepath)
            all_stats.append((difficulty, stats))

            # Original board
            doc.add_heading('Original Puzzle:', level=3)
            p = doc.add_paragraph()
            run = p.add_run(board_to_str(stats['original']))
            run.font.name = 'Consolas'
            run.font.size = Pt(10)

            # Solution
            if stats['solution']:
                doc.add_heading('Solution:', level=3)
                p = doc.add_paragraph()
                run = p.add_run(board_to_str(stats['solution']))
                run.font.name = 'Consolas'
                run.font.size = Pt(10)
            else:
                doc.add_paragraph('No solution found.', style='Intense Quote')

            # Stats
            doc.add_heading('Statistics:', level=3)
            stats_table = doc.add_table(rows=4, cols=2)
            stats_table.style = 'Table Grid'
            stats_table.alignment = WD_TABLE_ALIGNMENT.LEFT

            cells = [
                ('BACKTRACK Calls', str(stats['calls'])),
                ('BACKTRACK Failures', str(stats['failures'])),
                ('Solve Time', f"{stats['time']:.4f} seconds"),
                ('Status', 'SOLVED' if stats['solved'] else 'FAILED'),
            ]
            for i, (label, value) in enumerate(cells):
                stats_table.cell(i, 0).text = label
                stats_table.cell(i, 1).text = value
                for cell in [stats_table.cell(i, 0), stats_table.cell(i, 1)]:
                    for para in cell.paragraphs:
                        for run in para.runs:
                            run.font.size = Pt(10)

            doc.add_paragraph('')

        except FileNotFoundError:
            doc.add_paragraph(f'ERROR: File {filepath} not found.')

    # =========================================================================
    # 8. STATISTICS ANALYSIS
    # =========================================================================
    doc.add_heading('8. Statistics Analysis', level=1)

    doc.add_heading('8.1 Summary Table', level=2)

    summary_table = doc.add_table(rows=len(all_stats)+1, cols=4)
    summary_table.style = 'Table Grid'
    summary_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header
    headers = ['Difficulty', 'BACKTRACK Calls', 'BACKTRACK Failures', 'Solve Time']
    for i, h in enumerate(headers):
        cell = summary_table.cell(0, i)
        cell.text = h
        for para in cell.paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    # Data
    for row_idx, (diff, stats) in enumerate(all_stats):
        summary_table.cell(row_idx+1, 0).text = diff
        summary_table.cell(row_idx+1, 1).text = str(stats['calls'])
        summary_table.cell(row_idx+1, 2).text = str(stats['failures'])
        summary_table.cell(row_idx+1, 3).text = f"{stats['time']:.4f}s"

    doc.add_paragraph('')

    doc.add_heading('8.2 Commentary on Results', level=2)

    for diff, stats in all_stats:
        doc.add_heading(f'{diff}:', level=3)
        calls = stats['calls']
        failures = stats['failures']

        if calls <= 1 and failures == 0:
            comment = (
                f'The AC-3 pre-processing step alone was sufficient to solve this puzzle. '
                f'With {calls} backtrack call(s) and 0 failures, the constraint propagation '
                f'reduced all domains to singleton values, meaning no guessing was needed. '
                f'This demonstrates the power of AC-3 on well-constrained, easy puzzles.'
            )
        elif failures == 0:
            comment = (
                f'The solver required {calls} backtrack calls but encountered 0 failures. '
                f'This means every choice made during the search was correct — the combination '
                f'of AC-3 pre-processing and forward checking with MRV was able to find '
                f'the solution without any dead ends. The puzzle, while not trivially solvable '
                f'by AC-3 alone, was well-suited to guided search.'
            )
        elif failures < 10:
            comment = (
                f'With {calls} backtrack calls and {failures} failure(s), the solver encountered '
                f'a few dead ends but recovered quickly. This indicates that the puzzle required '
                f'some trial-and-error, but the MRV heuristic and forward checking kept the '
                f'search efficient by detecting failures early.'
            )
        elif failures < 50:
            comment = (
                f'The solver needed {calls} backtrack calls and hit {failures} failures. '
                f'This represents moderate difficulty — the puzzle has configurations where '
                f'forward checking cannot immediately detect contradictions, requiring deeper '
                f'exploration. The MRV heuristic helps by focusing on the most constrained cells first.'
            )
        else:
            comment = (
                f'This puzzle required significant backtracking: {calls} calls and {failures} failures. '
                f'The high number of failures indicates many dead-end paths in the search tree. '
                f'Despite this, the combination of AC-3, forward checking, and MRV still solves '
                f'the puzzle efficiently compared to brute force (which could require millions of attempts).'
            )
        doc.add_paragraph(comment)

    # =========================================================================
    # 9. CODE STRUCTURE
    # =========================================================================
    doc.add_heading('9. Code Structure Overview', level=1)
    doc.add_paragraph(
        'The codebase is organized as follows:\n\n'
        'Q_3.py — Main file containing:\n'
        '  - CSP Solver Engine (all algorithm implementations)\n'
        '  - Pygame GUI Application (visualization)\n\n'
        'Key Functions:\n'
        '  - get_neighbors(row, col) — Returns all constrained peer cells\n'
        '  - read_board(filename) — Loads puzzle from text file\n'
        '  - setup_domains(board) — Initializes CSP domains\n'
        '  - ac3(domains) — AC-3 arc consistency algorithm\n'
        '  - forward_check(domains, row, col, value) — Forward checking\n'
        '  - solve(board, domains, step_callback) — Backtracking search\n\n'
        'Puzzle Files:\n'
        '  - easy.txt — Easy difficulty puzzle\n'
        '  - medium.txt — Medium difficulty puzzle\n'
        '  - hard.txt — Hard difficulty puzzle\n'
        '  - expert.txt — Very Hard (Expert) difficulty puzzle\n\n'
        'Pygame GUI Features:\n'
        '  - Animated step-by-step solving visualization\n'
        '  - Instant solve mode (shows result immediately)\n'
        '  - Stop button to cancel solving mid-run\n'
        '  - 4 difficulty level buttons\n'
        '  - Real-time statistics display (backtrack calls, failures, time)'
    )

    # =========================================================================
    # 10. CONCLUSION
    # =========================================================================
    doc.add_heading('10. Conclusion', level=1)
    doc.add_paragraph(
        'This CSP-based Sudoku solver demonstrates how combining multiple AI techniques — '
        'AC-3 constraint propagation, forward checking, and backtracking search with the MRV '
        'heuristic — creates an efficient and robust solver capable of handling puzzles '
        'across all difficulty levels.\n\n'
        'Key takeaways:\n\n'
        '1. AC-3 pre-processing is highly effective at reducing the search space. For easy '
        'puzzles, it can solve the puzzle entirely without any backtracking.\n\n'
        '2. Forward checking provides early failure detection during search, preventing '
        'the solver from exploring paths that are already doomed to fail.\n\n'
        '3. The MRV heuristic guides the search to focus on the most constrained variables '
        'first, which leads to earlier detection of dead ends and a smaller search tree.\n\n'
        '4. The statistics clearly show that harder puzzles require more backtracking calls '
        'and failures, confirming that difficulty correlates with the size of the search '
        'space that cannot be pruned by constraint propagation alone.\n\n'
        'Together, these techniques transform an exponentially large search problem into '
        'one that can be solved in milliseconds for most Sudoku puzzles.'
    )

    # Save the document
    output_path = os.path.join(script_dir, 'CSP_Sudoku_Solver_Report.docx')
    doc.save(output_path)
    print(f"\nReport saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    # Need to avoid pygame window from opening
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    create_report()
