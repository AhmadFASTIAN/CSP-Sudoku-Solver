"""
==============================================================================
CSP-Based Sudoku Solver with Pygame Visualization
==============================================================================
Uses Backtracking Search + Forward Checking + AC-3 to solve Sudoku puzzles.
Includes a polished Pygame UI that visualizes how the AI solves each puzzle
step-by-step across 4 difficulty levels: Easy, Medium, Hard, Very Hard.

Deliverables tracked:
  - BACKTRACK function call count
  - BACKTRACK failure count (returned failure)

Author: AI Assignment 05
==============================================================================
"""

import pygame
import sys
import os
import copy
import threading
import time
from collections import deque

# =============================================================================
# INITIALIZE PYGAME
# =============================================================================
pygame.init()

# =============================================================================
# WINDOW CONFIGURATION
# =============================================================================
WIDTH, HEIGHT = 750, 870
GRID_ORIGIN_X = 50
GRID_ORIGIN_Y = 120
CELL_SIZE = 65
GRID_SIZE = CELL_SIZE * 9  # 585

FPS = 60

# =============================================================================
# COLOR PALETTE — Premium Dark Theme
# =============================================================================
BG_COLOR          = (15, 15, 30)        # Deep navy background
BG_GRADIENT_TOP   = (20, 20, 45)        # Gradient top
BG_GRADIENT_BOT   = (10, 10, 25)        # Gradient bottom
GRID_BG           = (25, 28, 50)        # Cell background
GRID_BG_ALT       = (30, 33, 58)        # Alternating 3x3 box background
CELL_HOVER        = (40, 45, 80)        # Hover highlight
THICK_LINE        = (180, 185, 220)     # 3x3 box borders
THIN_LINE         = (55, 60, 90)        # Cell borders
GIVEN_COLOR       = (220, 225, 240)     # Given (original) numbers — white
SOLVED_COLOR      = (0, 220, 180)       # Solved numbers — teal/cyan
TRYING_COLOR      = (255, 200, 60)      # Currently trying — amber
FAIL_COLOR        = (255, 70, 70)       # Failed attempt — red flash
TITLE_COLOR       = (0, 220, 180)       # Title text — teal
SUBTITLE_COLOR    = (120, 130, 170)     # Subtitle text — muted blue
STATS_COLOR       = (160, 170, 210)     # Stats text
BTN_NORMAL        = (35, 40, 75)        # Button normal
BTN_HOVER         = (50, 60, 110)       # Button hover
BTN_ACTIVE        = (0, 180, 150)       # Button active (selected)
BTN_TEXT           = (200, 210, 240)     # Button text
BTN_TEXT_ACTIVE    = (255, 255, 255)     # Active button text
SOLVE_BTN_COLOR   = (0, 180, 140)       # Solve button
SOLVE_BTN_HOVER   = (0, 210, 165)       # Solve button hover
INSTANT_BTN_COLOR = (80, 120, 220)      # Instant solve button
INSTANT_BTN_HOVER = (100, 145, 255)     # Instant solve hover
STOP_BTN_COLOR    = (200, 120, 0)       # Stop button
STOP_BTN_HOVER    = (240, 150, 20)      # Stop button hover
RESET_BTN_COLOR   = (180, 50, 50)       # Reset button
RESET_BTN_HOVER   = (220, 70, 70)       # Reset button hover
PROGRESS_BG       = (30, 35, 60)        # Progress bar background
PROGRESS_FILL     = (0, 200, 160)       # Progress bar fill
HIGHLIGHT_BOX     = (0, 220, 180, 30)   # Box highlight with alpha

# =============================================================================
# FONTS
# =============================================================================
try:
    FONT_NUM_GIVEN  = pygame.font.SysFont("Segoe UI", 32, bold=True)
    FONT_NUM_SOLVED = pygame.font.SysFont("Segoe UI", 30)
    FONT_TITLE      = pygame.font.SysFont("Segoe UI", 36, bold=True)
    FONT_SUBTITLE   = pygame.font.SysFont("Segoe UI", 16)
    FONT_BTN        = pygame.font.SysFont("Segoe UI", 18, bold=True)
    FONT_STATS      = pygame.font.SysFont("Segoe UI", 16)
    FONT_STATS_NUM  = pygame.font.SysFont("Segoe UI", 18, bold=True)
    FONT_LABEL      = pygame.font.SysFont("Segoe UI", 14)
except:
    FONT_NUM_GIVEN  = pygame.font.Font(None, 36)
    FONT_NUM_SOLVED = pygame.font.Font(None, 34)
    FONT_TITLE      = pygame.font.Font(None, 40)
    FONT_SUBTITLE   = pygame.font.Font(None, 20)
    FONT_BTN        = pygame.font.Font(None, 22)
    FONT_STATS      = pygame.font.Font(None, 20)
    FONT_STATS_NUM  = pygame.font.Font(None, 22)
    FONT_LABEL      = pygame.font.Font(None, 18)


# =============================================================================
# CSP SOLVER — Backtracking + Forward Checking + AC-3
# =============================================================================

# Global counters for Deliverable 3
backtrack_calls = 0
backtrack_failures = 0


def get_neighbors(row, col):
    """
    Find all cells that share a constraint with (row, col).
    Returns cells in the same row, column, and 3x3 box.
    """
    neighbors = []

    # Same row
    for c in range(9):
        if c != col:
            neighbors.append((row, c))

    # Same column
    for r in range(9):
        if r != row:
            neighbors.append((r, col))

    # Same 3x3 box
    start_r = (row // 3) * 3
    start_c = (col // 3) * 3
    for r in range(start_r, start_r + 3):
        for c in range(start_c, start_c + 3):
            if r != row or c != col:
                if (r, c) not in neighbors:
                    neighbors.append((r, c))

    return neighbors


def read_board(filename):
    """Read a 9x9 Sudoku board from a text file. 0 = empty cell."""
    board = []
    with open(filename, 'r') as file:
        for line in file:
            line = line.strip()
            if line:
                row = [int(ch) for ch in line]
                board.append(row)
    return board


def setup_domains(board):
    """
    Create initial domains for all cells.
    Empty cells (0) get domain [1..9], given cells get [value].
    """
    domains = {}
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                domains[(r, c)] = [1, 2, 3, 4, 5, 6, 7, 8, 9]
            else:
                domains[(r, c)] = [board[r][c]]
    return domains


def ac3(domains):
    """
    AC-3 (Arc Consistency 3) algorithm.
    Enforces arc consistency by removing values that have no support
    from binary constraints. Narrows domains before backtracking.
    """
    # Build the initial queue of all arcs
    queue = []
    for r in range(9):
        for c in range(9):
            for nr, nc in get_neighbors(r, c):
                queue.append(((r, c), (nr, nc)))

    while len(queue) > 0:
        (r1, c1), (r2, c2) = queue.pop(0)

        revised = False

        # If the neighbor is fixed to one value, remove it from our domain
        if len(domains[(r2, c2)]) == 1:
            val = domains[(r2, c2)][0]
            if val in domains[(r1, c1)] and len(domains[(r1, c1)]) > 1:
                domains[(r1, c1)].remove(val)
                revised = True

        # If domain changed, re-check all neighbors of this cell
        if revised:
            if len(domains[(r1, c1)]) == 0:
                return False  # Contradiction — no valid values left

            for nr, nc in get_neighbors(r1, c1):
                if (nr, nc) != (r2, c2):
                    queue.append(((nr, nc), (r1, c1)))

    return True


def forward_check(domains, row, col, value):
    """
    Forward checking: after assigning value to (row, col),
    remove it from all neighbors' domains. Returns a NEW copy
    of domains, or False if any neighbor domain becomes empty.
    """
    new_domains = {}
    for key in domains:
        new_domains[key] = list(domains[key])

    for nr, nc in get_neighbors(row, col):
        if value in new_domains[(nr, nc)]:
            new_domains[(nr, nc)].remove(value)
            if len(new_domains[(nr, nc)]) == 0:
                return False  # Dead end

    return new_domains


# Global cancel flag — set to True to abort the solver mid-run
cancel_flag = False


def solve(board, domains, step_callback=None):
    """
    Backtracking search with MRV heuristic, forward checking, and AC-3.
    
    Args:
        board: 9x9 grid (modified in place)
        domains: domain dict
        step_callback: optional function(row, col, value, action) for UI
            action is 'try', 'place', 'fail', or 'undo'
    
    Returns:
        True if solved, False otherwise.
    """
    global backtrack_calls, backtrack_failures, cancel_flag

    # Check if we've been asked to stop
    if cancel_flag:
        return False

    backtrack_calls += 1

    # ---- MRV: find cell with fewest remaining values ----
    min_options = 10
    best_r, best_c = -1, -1

    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                if len(domains[(r, c)]) < min_options:
                    min_options = len(domains[(r, c)])
                    best_r, best_c = r, c

    # If no empty cells found → puzzle is solved!
    if best_r == -1:
        return True

    # ---- Try each value in the selected cell's domain ----
    for value in domains[(best_r, best_c)]:
        # Check cancel before each attempt
        if cancel_flag:
            return False

        # Notify UI: trying this value
        if step_callback:
            step_callback(best_r, best_c, value, 'try')

        board[best_r][best_c] = value

        # Forward checking — prune neighbor domains
        new_domains = forward_check(domains, best_r, best_c, value)

        if new_domains is not False:
            new_domains[(best_r, best_c)] = [value]

            # Notify UI: value placed successfully
            if step_callback:
                step_callback(best_r, best_c, value, 'place')

            # Recurse
            if solve(board, new_domains, step_callback):
                return True

        # Undo — this value didn't work
        board[best_r][best_c] = 0

        # Notify UI: undo this value
        if step_callback:
            step_callback(best_r, best_c, 0, 'undo')

    # All values exhausted — backtrack failure
    backtrack_failures += 1

    # Notify UI: failure at this cell
    if step_callback:
        step_callback(best_r, best_c, 0, 'fail')

    return False


# =============================================================================
# PYGAME APPLICATION CLASS
# =============================================================================

class SudokuApp:
    """Main Pygame application for the Sudoku CSP Solver visualization."""

    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("CSP Sudoku Solver — Backtracking + AC-3")
        self.clock = pygame.time.Clock()

        # Get script directory for loading puzzle files
        self.script_dir = os.path.dirname(os.path.abspath(__file__))

        # Puzzle files for each difficulty level
        self.difficulties = [
            ("Easy", "easy.txt"),
            ("Medium", "medium.txt"),
            ("Hard", "hard.txt"),
            ("Very Hard", "expert.txt"),
        ]

        # State variables
        self.current_difficulty = 0          # Index into self.difficulties
        self.original_board = [[0]*9 for _ in range(9)]  # Original puzzle
        self.board = [[0]*9 for _ in range(9)]            # Current (solving) board
        self.given_cells = set()             # Set of (r,c) that are given clues
        self.solving = False                 # Is solver running?
        self.solved = False                  # Is puzzle solved?
        self.solve_thread = None             # Background solver thread

        # Animation state
        self.cell_states = {}                # (r,c) -> 'try'|'place'|'fail'|'undo'
        self.cell_flash_time = {}            # (r,c) -> timestamp of last state change
        self.animation_speed = 0.03          # Seconds between steps
        self.solve_steps = []                # Queue of (r,c,val,action) for animation
        self.step_lock = threading.Lock()

        # Stats
        self.stats = {'backtrack_calls': 0, 'failures': 0, 'time': 0.0}

        # Buttons
        self.buttons = {}
        self._create_buttons()

        # Load the first puzzle
        self._load_puzzle(0)

    def _create_buttons(self):
        """Create button rectangles for difficulty levels and actions."""
        # Difficulty buttons — horizontal row below the grid
        btn_y = GRID_ORIGIN_Y + GRID_SIZE + 20
        btn_w = 120
        btn_h = 40
        total_w = 4 * btn_w + 3 * 15
        start_x = GRID_ORIGIN_X + (GRID_SIZE - total_w) // 2

        for i, (name, _) in enumerate(self.difficulties):
            x = start_x + i * (btn_w + 15)
            self.buttons[f'diff_{i}'] = {
                'rect': pygame.Rect(x, btn_y, btn_w, btn_h),
                'label': name,
                'type': 'difficulty',
                'index': i,
            }

        # Action buttons — Row 1: Solve (animated) + Instant Solve
        action_y = btn_y + 55
        solve_w, inst_w = 190, 190
        gap = 15
        total_row1 = solve_w + inst_w + gap
        row1_start = GRID_ORIGIN_X + (GRID_SIZE - total_row1) // 2

        self.buttons['solve'] = {
            'rect': pygame.Rect(row1_start, action_y, solve_w, 44),
            'label': 'SOLVE (Animated)',
            'type': 'action',
        }
        self.buttons['instant'] = {
            'rect': pygame.Rect(row1_start + solve_w + gap, action_y, inst_w, 44),
            'label': 'INSTANT SOLVE',
            'type': 'action',
        }

        # Action buttons — Row 2: Stop + Reset
        row2_y = action_y + 52
        stop_w, reset_w = 190, 190
        total_row2 = stop_w + reset_w + gap
        row2_start = GRID_ORIGIN_X + (GRID_SIZE - total_row2) // 2

        self.buttons['stop'] = {
            'rect': pygame.Rect(row2_start, row2_y, stop_w, 40),
            'label': 'STOP',
            'type': 'action',
        }
        self.buttons['reset'] = {
            'rect': pygame.Rect(row2_start + stop_w + gap, row2_y, reset_w, 40),
            'label': 'RESET',
            'type': 'action',
        }

    def _load_puzzle(self, index):
        """Load a puzzle by difficulty index."""
        self.current_difficulty = index
        name, filename = self.difficulties[index]
        filepath = os.path.join(self.script_dir, filename)

        try:
            self.original_board = read_board(filepath)
        except FileNotFoundError:
            print(f"[ERROR] File not found: {filepath}")
            self.original_board = [[0]*9 for _ in range(9)]

        # Deep copy for the working board
        self.board = [row[:] for row in self.original_board]

        # Track which cells are given (non-zero in original)
        self.given_cells = set()
        for r in range(9):
            for c in range(9):
                if self.original_board[r][c] != 0:
                    self.given_cells.add((r, c))

        # Reset state
        self.solving = False
        self.solved = False
        self.cell_states = {}
        self.cell_flash_time = {}
        self.solve_steps = []
        self.stats = {'backtrack_calls': 0, 'failures': 0, 'time': 0.0}

    def _step_callback(self, row, col, value, action):
        """
        Called by the solver thread for each step.
        Pushes animation steps into a thread-safe queue.
        """
        with self.step_lock:
            self.solve_steps.append((row, col, value, action))
        # Throttle the solver so the UI can keep up
        time.sleep(self.animation_speed)

    def _solver_worker(self, instant=False):
        """Run the solver in a background thread."""
        global backtrack_calls, backtrack_failures, cancel_flag

        backtrack_calls = 0
        backtrack_failures = 0
        cancel_flag = False

        # Work on a copy of the board
        work_board = [row[:] for row in self.original_board]
        domains = setup_domains(work_board)

        start_time = time.time()

        # Step 1: Pre-process with AC-3
        ac3_ok = ac3(domains)

        if ac3_ok and not cancel_flag:
            # Step 2: Backtracking search with visualization callback
            callback = None if instant else self._step_callback
            result = solve(work_board, domains, step_callback=callback)
        else:
            result = False

        elapsed = time.time() - start_time

        # Check if cancelled
        was_cancelled = cancel_flag

        # Push a final "done" signal
        with self.step_lock:
            if was_cancelled:
                self.solve_steps.append(('CANCELLED',))
            else:
                self.solve_steps.append(('DONE', result, backtrack_calls, backtrack_failures, elapsed, work_board))

    def _start_solving(self, instant=False):
        """Kick off the solver in a background thread."""
        if self.solving:
            return

        # Reset the board to the original puzzle
        self.board = [row[:] for row in self.original_board]
        self.cell_states = {}
        self.cell_flash_time = {}
        self.solve_steps = []
        self.solved = False
        self.solving = True

        self.solve_thread = threading.Thread(target=self._solver_worker, args=(instant,), daemon=True)
        self.solve_thread.start()

    def _stop_solving(self):
        """Stop a running solver."""
        global cancel_flag
        if self.solving:
            cancel_flag = True
            # Wait briefly for the thread to finish
            if self.solve_thread and self.solve_thread.is_alive():
                self.solve_thread.join(timeout=2.0)
            self.solving = False
            self.solve_steps = []

    def _reset(self):
        """Reset to the unsolved puzzle state."""
        self._stop_solving()
        self._load_puzzle(self.current_difficulty)

    def _process_solve_steps(self):
        """Process queued animation steps from the solver thread."""
        with self.step_lock:
            steps = self.solve_steps[:]
            self.solve_steps = []

        if not steps:
            return

        now = time.time()

        for step in steps:
            if step[0] == 'CANCELLED':
                # Solver was cancelled
                self.solving = False
                self.board = [row[:] for row in self.original_board]
                self.cell_states = {}
            elif step[0] == 'DONE':
                # Final signal: (DONE, result, calls, failures, time, final_board)
                _, result, calls, failures, elapsed, final_board = step
                self.solving = False
                self.solved = result
                self.stats = {
                    'backtrack_calls': calls,
                    'failures': failures,
                    'time': elapsed,
                }
                if final_board:
                    self.board = [row[:] for row in final_board]
                # Clear all flash states — mark solved cells green
                self.cell_states = {}
                if result:
                    for r in range(9):
                        for c in range(9):
                            if (r, c) not in self.given_cells:
                                self.cell_states[(r, c)] = 'place'
                                self.cell_flash_time[(r, c)] = now
            else:
                row, col, value, action = step
                self.board[row][col] = value
                self.cell_states[(row, col)] = action
                self.cell_flash_time[(row, col)] = now

    # =========================================================================
    # DRAWING
    # =========================================================================

    def _draw_background(self):
        """Draw a subtle gradient background."""
        for y in range(HEIGHT):
            t = y / HEIGHT
            r = int(BG_GRADIENT_TOP[0] * (1 - t) + BG_GRADIENT_BOT[0] * t)
            g = int(BG_GRADIENT_TOP[1] * (1 - t) + BG_GRADIENT_BOT[1] * t)
            b = int(BG_GRADIENT_TOP[2] * (1 - t) + BG_GRADIENT_BOT[2] * t)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WIDTH, y))

    def _draw_title(self):
        """Draw the title bar at the top."""
        # Main title
        title_surf = FONT_TITLE.render("SUDOKU  CSP  SOLVER", True, TITLE_COLOR)
        title_rect = title_surf.get_rect(centerx=WIDTH // 2, y=20)
        self.screen.blit(title_surf, title_rect)

        # Subtitle
        sub_text = "Backtracking  +  Forward Checking  +  AC-3"
        sub_surf = FONT_SUBTITLE.render(sub_text, True, SUBTITLE_COLOR)
        sub_rect = sub_surf.get_rect(centerx=WIDTH // 2, y=62)
        self.screen.blit(sub_surf, sub_rect)

        # Current difficulty label
        diff_name = self.difficulties[self.current_difficulty][0].upper()
        diff_surf = FONT_BTN.render(f"Level: {diff_name}", True, SOLVED_COLOR)
        diff_rect = diff_surf.get_rect(centerx=WIDTH // 2, y=88)
        self.screen.blit(diff_surf, diff_rect)

    def _draw_grid(self):
        """Draw the 9x9 Sudoku grid with cells and numbers."""
        now = time.time()

        for r in range(9):
            for c in range(9):
                x = GRID_ORIGIN_X + c * CELL_SIZE
                y = GRID_ORIGIN_Y + r * CELL_SIZE

                # Determine cell background color
                box_idx = (r // 3) * 3 + (c // 3)
                if box_idx % 2 == 0:
                    bg = GRID_BG
                else:
                    bg = GRID_BG_ALT

                # Flash effects for solver animation
                state = self.cell_states.get((r, c))
                flash_time = self.cell_flash_time.get((r, c), 0)
                age = now - flash_time

                if state == 'try' and age < 0.5:
                    # Amber flash when trying a value
                    alpha = max(0, 1 - age * 2)
                    bg = self._blend_color(bg, (80, 60, 15), alpha * 0.6)
                elif state == 'place':
                    # Teal highlight for placed values
                    bg = self._blend_color(bg, (0, 60, 50), 0.4)
                elif state == 'fail' and age < 0.3:
                    # Red flash on failure
                    alpha = max(0, 1 - age * 3)
                    bg = self._blend_color(bg, (80, 20, 20), alpha * 0.7)

                # Draw cell background
                cell_rect = pygame.Rect(x + 1, y + 1, CELL_SIZE - 2, CELL_SIZE - 2)
                pygame.draw.rect(self.screen, bg, cell_rect, border_radius=3)

                # Draw cell borders (thin)
                pygame.draw.rect(self.screen, THIN_LINE,
                                 pygame.Rect(x, y, CELL_SIZE, CELL_SIZE), 1)

                # Draw number
                val = self.board[r][c]
                if val != 0:
                    if (r, c) in self.given_cells:
                        # Given number — bold white
                        num_surf = FONT_NUM_GIVEN.render(str(val), True, GIVEN_COLOR)
                    else:
                        # Solved/trying number — color based on state
                        if state == 'try':
                            color = TRYING_COLOR
                        elif state == 'fail':
                            color = FAIL_COLOR
                        else:
                            color = SOLVED_COLOR
                        num_surf = FONT_NUM_SOLVED.render(str(val), True, color)

                    num_rect = num_surf.get_rect(center=(x + CELL_SIZE // 2,
                                                          y + CELL_SIZE // 2))
                    self.screen.blit(num_surf, num_rect)

        # Draw thick 3x3 box borders
        for i in range(10):
            thickness = 3 if i % 3 == 0 else 0
            if thickness > 0:
                # Horizontal
                start_y = GRID_ORIGIN_Y + i * CELL_SIZE
                pygame.draw.line(self.screen, THICK_LINE,
                                 (GRID_ORIGIN_X, start_y),
                                 (GRID_ORIGIN_X + GRID_SIZE, start_y), thickness)
                # Vertical
                start_x = GRID_ORIGIN_X + i * CELL_SIZE
                pygame.draw.line(self.screen, THICK_LINE,
                                 (start_x, GRID_ORIGIN_Y),
                                 (start_x, GRID_ORIGIN_Y + GRID_SIZE), thickness)

        # Outer border (extra thick)
        outer = pygame.Rect(GRID_ORIGIN_X, GRID_ORIGIN_Y, GRID_SIZE, GRID_SIZE)
        pygame.draw.rect(self.screen, THICK_LINE, outer, 4, border_radius=2)

    def _draw_buttons(self, mouse_pos):
        """Draw all buttons with hover effects."""
        for key, btn in self.buttons.items():
            rect = btn['rect']
            is_hover = rect.collidepoint(mouse_pos)

            if btn['type'] == 'difficulty':
                is_active = btn['index'] == self.current_difficulty
                if is_active:
                    color = BTN_ACTIVE
                    text_color = BTN_TEXT_ACTIVE
                elif is_hover:
                    color = BTN_HOVER
                    text_color = BTN_TEXT
                else:
                    color = BTN_NORMAL
                    text_color = BTN_TEXT

                pygame.draw.rect(self.screen, color, rect, border_radius=8)
                # Active indicator dot
                if is_active:
                    pygame.draw.rect(self.screen, BTN_TEXT_ACTIVE, rect, 2, border_radius=8)

            elif key == 'solve':
                color = SOLVE_BTN_HOVER if is_hover else SOLVE_BTN_COLOR
                if self.solving:
                    color = (60, 60, 80)  # Dimmed while solving
                pygame.draw.rect(self.screen, color, rect, border_radius=10)
                if is_hover and not self.solving:
                    glow = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
                    pygame.draw.rect(glow, (0, 210, 165, 40),
                                     glow.get_rect(), border_radius=12)
                    self.screen.blit(glow, (rect.x - 4, rect.y - 4))
                    pygame.draw.rect(self.screen, color, rect, border_radius=10)

            elif key == 'instant':
                color = INSTANT_BTN_HOVER if is_hover else INSTANT_BTN_COLOR
                if self.solving:
                    color = (60, 60, 80)  # Dimmed while solving
                pygame.draw.rect(self.screen, color, rect, border_radius=10)
                if is_hover and not self.solving:
                    glow = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
                    pygame.draw.rect(glow, (100, 145, 255, 40),
                                     glow.get_rect(), border_radius=12)
                    self.screen.blit(glow, (rect.x - 4, rect.y - 4))
                    pygame.draw.rect(self.screen, color, rect, border_radius=10)

            elif key == 'stop':
                if self.solving:
                    color = STOP_BTN_HOVER if is_hover else STOP_BTN_COLOR
                else:
                    color = (45, 45, 65)  # Dimmed when not solving
                pygame.draw.rect(self.screen, color, rect, border_radius=10)
                if is_hover and self.solving:
                    glow = pygame.Surface((rect.width + 8, rect.height + 8), pygame.SRCALPHA)
                    pygame.draw.rect(glow, (240, 150, 20, 40),
                                     glow.get_rect(), border_radius=12)
                    self.screen.blit(glow, (rect.x - 4, rect.y - 4))
                    pygame.draw.rect(self.screen, color, rect, border_radius=10)

            elif key == 'reset':
                color = RESET_BTN_HOVER if is_hover else RESET_BTN_COLOR
                pygame.draw.rect(self.screen, color, rect, border_radius=10)

            # Button text
            label = btn['label']
            if key == 'solve' and self.solving:
                label = "SOLVING..."
            elif key == 'solve' and self.solved:
                label = "SOLVED!"

            text_surf = FONT_BTN.render(label, True,
                                         BTN_TEXT_ACTIVE if key in ('solve', 'reset', 'instant', 'stop') else text_color)
            text_rect = text_surf.get_rect(center=rect.center)
            self.screen.blit(text_surf, text_rect)

    def _draw_stats(self):
        """Draw solving statistics below the buttons."""
        stats_y = GRID_ORIGIN_Y + GRID_SIZE + 175

        if self.solved or self.stats['backtrack_calls'] > 0:
            # Draw stats panel background
            panel = pygame.Rect(GRID_ORIGIN_X, stats_y - 5, GRID_SIZE, 65)
            pygame.draw.rect(self.screen, (20, 25, 50), panel, border_radius=10)
            pygame.draw.rect(self.screen, (40, 50, 90), panel, 1, border_radius=10)

            # Stats text
            col1_x = GRID_ORIGIN_X + 20
            col2_x = GRID_ORIGIN_X + 220
            col3_x = GRID_ORIGIN_X + 420

            # Backtrack Calls
            label1 = FONT_LABEL.render("BACKTRACK Calls", True, SUBTITLE_COLOR)
            self.screen.blit(label1, (col1_x, stats_y))
            val1 = FONT_STATS_NUM.render(str(self.stats['backtrack_calls']), True, SOLVED_COLOR)
            self.screen.blit(val1, (col1_x, stats_y + 22))

            # Failures
            label2 = FONT_LABEL.render("BACKTRACK Failures", True, SUBTITLE_COLOR)
            self.screen.blit(label2, (col2_x, stats_y))
            val2 = FONT_STATS_NUM.render(str(self.stats['failures']), True,
                                          FAIL_COLOR if self.stats['failures'] > 0 else SOLVED_COLOR)
            self.screen.blit(val2, (col2_x, stats_y + 22))

            # Time
            label3 = FONT_LABEL.render("Solve Time", True, SUBTITLE_COLOR)
            self.screen.blit(label3, (col3_x, stats_y))
            val3 = FONT_STATS_NUM.render(f"{self.stats['time']:.3f}s", True, TRYING_COLOR)
            self.screen.blit(val3, (col3_x, stats_y + 22))

        elif not self.solving:
            # Instruction text
            hint = FONT_STATS.render("Select a difficulty and click SOLVE to watch the AI work!",
                                      True, SUBTITLE_COLOR)
            hint_rect = hint.get_rect(centerx=WIDTH // 2, y=stats_y + 15)
            self.screen.blit(hint, hint_rect)

    def _draw_solving_indicator(self):
        """Draw a pulsing indicator while solving."""
        if self.solving:
            t = time.time() % 1.0
            alpha = int(128 + 127 * abs(2 * t - 1))
            indicator = FONT_LABEL.render("AI is solving...", True,
                                           (0, min(255, alpha), min(200, alpha)))
            rect = indicator.get_rect(centerx=WIDTH // 2,
                                       y=GRID_ORIGIN_Y + GRID_SIZE + 130 + 20)
            self.screen.blit(indicator, rect)

    @staticmethod
    def _blend_color(base, overlay, alpha):
        """Blend two colors with a given alpha factor."""
        return tuple(
            int(base[i] * (1 - alpha) + overlay[i] * alpha)
            for i in range(3)
        )

    # =========================================================================
    # MAIN LOOP
    # =========================================================================

    def run(self):
        """Main application loop."""
        running = True

        while running:
            mouse_pos = pygame.mouse.get_pos()

            # ---- EVENT HANDLING ----
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for key, btn in self.buttons.items():
                        if btn['rect'].collidepoint(event.pos):
                            # Stop and Reset always work
                            if key == 'stop':
                                self._stop_solving()
                            elif key == 'reset':
                                self._reset()
                            # Other buttons only work when NOT solving
                            elif not self.solving:
                                if btn['type'] == 'difficulty':
                                    self._load_puzzle(btn['index'])
                                elif key == 'solve':
                                    self._start_solving(instant=False)
                                elif key == 'instant':
                                    self._start_solving(instant=True)

                elif event.type == pygame.KEYDOWN:
                    # Keyboard shortcuts
                    if event.key == pygame.K_SPACE and not self.solving:
                        self._start_solving(instant=False)
                    elif event.key == pygame.K_s and self.solving:
                        self._stop_solving()
                    elif event.key == pygame.K_r:
                        self._reset()
                    elif event.key == pygame.K_1 and not self.solving:
                        self._load_puzzle(0)
                    elif event.key == pygame.K_2 and not self.solving:
                        self._load_puzzle(1)
                    elif event.key == pygame.K_3 and not self.solving:
                        self._load_puzzle(2)
                    elif event.key == pygame.K_4 and not self.solving:
                        self._load_puzzle(3)
                    elif event.key == pygame.K_ESCAPE:
                        running = False

            # ---- PROCESS SOLVER ANIMATION STEPS (always check, not just when solving) ----
            self._process_solve_steps()

            # ---- DRAWING ----
            self._draw_background()
            self._draw_title()
            self._draw_grid()
            self._draw_buttons(mouse_pos)
            self._draw_stats()
            self._draw_solving_indicator()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


# =============================================================================
# ENTRY POINT
# =============================================================================
if __name__ == "__main__":
    app = SudokuApp()
    app.run()