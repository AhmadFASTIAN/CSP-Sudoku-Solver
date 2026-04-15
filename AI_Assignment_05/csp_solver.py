"""
==============================================================================
CSP-Based Sudoku Solver
==============================================================================
This module implements a Constraint Satisfaction Problem (CSP) solver for
Sudoku puzzles using:
  1. Backtracking Search — systematic depth-first exploration of assignments
  2. Forward Checking — prune neighbor domains after each assignment
  3. AC-3 (Arc Consistency 3) — enforce arc consistency to further prune domains
  4. MRV Heuristic — select the variable with the fewest remaining values
  5. LCV Heuristic — order values by least constraining effect

The solver tracks statistics:
  - backtrack_calls: how many times the backtrack function was invoked
  - failures: how many times the backtrack function returned failure

Author: AI Assignment 05
==============================================================================
"""

from collections import deque
import copy


# =============================================================================
# BOARD I/O
# =============================================================================

def load_board(filename):
    """
    Load a Sudoku board from a text file.
    
    File format:
      - Exactly 9 lines
      - Each line contains exactly 9 digits (0-9)
      - 0 represents an empty cell
    
    Args:
        filename (str): Path to the puzzle text file.
    
    Returns:
        list[list[int]]: 9x9 grid of integers.
    """
    board = []
    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if line:  # skip empty lines
                row = [int(ch) for ch in line]
                board.append(row)
    return board


def board_from_domains(domains):
    """
    Convert a solved domains dictionary back into a 9x9 grid.
    
    Args:
        domains (dict): Mapping of (row, col) -> [value].
    
    Returns:
        list[list[int]]: 9x9 grid of integers.
    """
    board = [[0] * 9 for _ in range(9)]
    for (r, c), vals in domains.items():
        board[r][c] = vals[0] if len(vals) == 1 else 0
    return board


# =============================================================================
# DOMAIN INITIALIZATION
# =============================================================================

def create_domains(board):
    """
    Initialize the domain for each cell in the Sudoku grid.
    
    For given (non-zero) cells, the domain is a singleton list [value].
    For empty (zero) cells, the domain starts as [1, 2, ..., 9].
    
    Args:
        board (list[list[int]]): 9x9 Sudoku grid.
    
    Returns:
        dict: Mapping of (row, col) -> list of possible values.
    """
    domains = {}
    for r in range(9):
        for c in range(9):
            if board[r][c] != 0:
                # Given cell — domain is fixed to its value
                domains[(r, c)] = [board[r][c]]
            else:
                # Empty cell — all digits are initially possible
                domains[(r, c)] = list(range(1, 10))
    return domains


# =============================================================================
# CONSTRAINT GRAPH — NEIGHBORS
# =============================================================================

# Cache neighbors for each cell to avoid recomputation
_neighbor_cache = {}


def get_neighbors(cell):
    """
    Return all peer cells that share a constraint with the given cell.
    
    A cell's neighbors are all other cells in the same:
      - Row (9 cells)
      - Column (9 cells)
      - 3x3 box (9 cells)
    Duplicates are removed, and the cell itself is excluded.
    
    Args:
        cell (tuple): (row, col) position.
    
    Returns:
        set: Set of (row, col) tuples representing all neighbors.
    """
    if cell in _neighbor_cache:
        return _neighbor_cache[cell]

    r, c = cell
    neighbors = set()

    # Same row
    for i in range(9):
        if i != c:
            neighbors.add((r, i))

    # Same column
    for i in range(9):
        if i != r:
            neighbors.add((i, c))

    # Same 3x3 box
    box_r, box_c = (r // 3) * 3, (c // 3) * 3
    for i in range(box_r, box_r + 3):
        for j in range(box_c, box_c + 3):
            if (i, j) != cell:
                neighbors.add((i, j))

    _neighbor_cache[cell] = neighbors
    return neighbors


# =============================================================================
# AC-3: ARC CONSISTENCY ALGORITHM
# =============================================================================

def revise(domains, xi, xj):
    """
    Revise the domain of xi to enforce arc consistency with xj.
    
    Remove any value from xi's domain for which there is NO valid
    value in xj's domain (i.e., a different value).
    
    The constraint is: xi != xj (all-different constraint in Sudoku).
    
    Args:
        domains (dict): Current domain mapping.
        xi (tuple): The cell whose domain we are revising.
        xj (tuple): The neighbor cell that constrains xi.
    
    Returns:
        bool: True if xi's domain was reduced, False otherwise.
    """
    revised = False
    for x in domains[xi][:]:  # iterate over a copy
        # If every value in xj's domain conflicts with x,
        # then x is not arc-consistent and must be removed.
        # For Sudoku's all-different constraint: x conflicts with y if x == y.
        if all(x == y for y in domains[xj]):
            domains[xi].remove(x)
            revised = True
    return revised


def ac3(domains, arcs=None):
    """
    AC-3 (Arc Consistency 3) algorithm.
    
    Enforces arc consistency across all arcs in the constraint graph.
    After running, every remaining value in each domain has at least one
    consistent assignment with each of its neighbors.
    
    Args:
        domains (dict): Current domain mapping (modified in-place).
        arcs (list, optional): Initial set of arcs to process. 
            If None, initializes with ALL arcs in the constraint graph.
    
    Returns:
        bool: True if arc consistency is achieved without any domain
              becoming empty. False if a domain was wiped out (inconsistency).
    """
    if arcs is None:
        # Initialize queue with all arcs (xi, xj) where xj is a neighbor of xi
        queue = deque()
        for xi in domains:
            for xj in get_neighbors(xi):
                queue.append((xi, xj))
    else:
        queue = deque(arcs)

    while queue:
        xi, xj = queue.popleft()
        if revise(domains, xi, xj):
            # If xi's domain is empty, we have an inconsistency
            if not domains[xi]:
                return False
            # Re-check all arcs pointing to xi (except from xj)
            for xk in get_neighbors(xi):
                if xk != xj:
                    queue.append((xk, xi))
    return True


# =============================================================================
# FORWARD CHECKING
# =============================================================================

def forward_check(domains, var, value):
    """
    Forward checking after assigning 'value' to 'var'.
    
    Removes 'value' from the domains of all neighbors of 'var'.
    If any neighbor's domain becomes empty, returns False (dead end).
    
    Args:
        domains (dict): Current domain mapping (modified in-place).
        var (tuple): The cell that was just assigned.
        value (int): The value assigned to var.
    
    Returns:
        bool: True if no domain was wiped out, False otherwise.
    """
    for neighbor in get_neighbors(var):
        if value in domains[neighbor]:
            domains[neighbor].remove(value)
            if not domains[neighbor]:
                # Neighbor has no valid values — dead end
                return False
    return True


# =============================================================================
# VARIABLE ORDERING — MRV (Minimum Remaining Values)
# =============================================================================

def select_variable(domains):
    """
    Select the next unassigned variable using the MRV heuristic.
    
    Chooses the cell with the smallest domain (most constrained).
    This reduces the branching factor and leads to earlier failure detection.
    
    Args:
        domains (dict): Current domain mapping.
    
    Returns:
        tuple: (row, col) of the most constrained unassigned cell.
    
    Raises:
        ValueError: If all variables are already assigned.
    """
    unassigned = [v for v in domains if len(domains[v]) > 1]
    if not unassigned:
        raise ValueError("No unassigned variables remaining.")
    return min(unassigned, key=lambda v: len(domains[v]))


# =============================================================================
# VALUE ORDERING — LCV (Least Constraining Value)
# =============================================================================

def order_domain_values(domains, var):
    """
    Order the values in var's domain using the LCV heuristic.
    
    Prefers values that rule out the fewest choices for neighbors,
    maximizing flexibility for future assignments.
    
    Args:
        domains (dict): Current domain mapping.
        var (tuple): The cell whose values we are ordering.
    
    Returns:
        list: Values from var's domain, sorted by LCV (ascending conflicts).
    """
    def count_conflicts(value):
        """Count how many neighbor domain values would be eliminated."""
        count = 0
        for neighbor in get_neighbors(var):
            if value in domains[neighbor] and len(domains[neighbor]) > 1:
                count += 1
        return count

    return sorted(domains[var], key=count_conflicts)


# =============================================================================
# BACKTRACKING SEARCH WITH FORWARD CHECKING + AC-3
# =============================================================================

def backtrack(domains, stats, step_callback=None):
    """
    Recursive backtracking search for CSP.
    
    Combines:
      - MRV heuristic for variable selection
      - LCV heuristic for value ordering
      - Forward checking after each assignment
      - AC-3 for full arc consistency enforcement
    
    Args:
        domains (dict): Current domain mapping.
        stats (dict): Statistics tracker with keys:
            'backtrack_calls' (int): incremented each call
            'failures' (int): incremented on failure (backtrack)
        step_callback (callable, optional): Called with (row, col, value)
            after each successful assignment, for GUI animation.
    
    Returns:
        dict or None: Solved domains if a solution is found, None otherwise.
    """
    stats['backtrack_calls'] += 1

    # ----- BASE CASE: All variables assigned -----
    if all(len(domains[v]) == 1 for v in domains):
        return domains

    # ----- SELECT the most constrained unassigned variable (MRV) -----
    var = select_variable(domains)

    # ----- TRY each value in order (LCV) -----
    for value in order_domain_values(domains, var):
        # Create a deep copy to allow backtracking
        new_domains = copy.deepcopy(domains)
        new_domains[var] = [value]

        # ----- FORWARD CHECKING: prune neighbors -----
        if forward_check(new_domains, var, value):
            # ----- AC-3: enforce full arc consistency -----
            # Only re-check arcs affected by the assignment
            affected_arcs = [(xk, var) for xk in get_neighbors(var)]
            if ac3(new_domains, arcs=affected_arcs):
                # Notify the GUI (if connected) about this assignment
                if step_callback:
                    step_callback(var[0], var[1], value)

                # ----- RECURSE -----
                result = backtrack(new_domains, stats, step_callback)
                if result is not None:
                    return result

    # ----- FAILURE: no value worked for this variable -----
    stats['failures'] += 1
    return None


# =============================================================================
# HIGH-LEVEL SOLVER ENTRY POINT
# =============================================================================

def solve(board, step_callback=None):
    """
    Solve a Sudoku puzzle using CSP with backtracking + AC-3.
    
    Steps:
      1. Create initial domains from the board
      2. Run AC-3 to enforce initial arc consistency (pre-processing)
      3. Run backtracking search with forward checking + AC-3
    
    Args:
        board (list[list[int]]): 9x9 Sudoku grid (0 = empty).
        step_callback (callable, optional): Called with (row, col, value)
            for each assignment during solving, used for GUI animation.
    
    Returns:
        tuple: (solution_grid, stats_dict)
            solution_grid (list[list[int]] or None): Solved 9x9 grid, or None.
            stats_dict (dict): {'backtrack_calls': int, 'failures': int}
    """
    # Initialize domains from the board
    domains = create_domains(board)

    # Statistics tracking
    stats = {'backtrack_calls': 0, 'failures': 0}

    # Pre-processing: enforce initial arc consistency with AC-3
    # This significantly reduces domains before backtracking begins
    if not ac3(domains):
        return None, stats

    # Run backtracking search
    result = backtrack(domains, stats, step_callback)

    if result is not None:
        return board_from_domains(result), stats
    else:
        return None, stats


# =============================================================================
# UTILITY: Pretty-print a board
# =============================================================================

def print_board(board):
    """
    Print a Sudoku board in a human-readable format with box separators.
    
    Args:
        board (list[list[int]]): 9x9 Sudoku grid.
    """
    for i, row in enumerate(board):
        if i % 3 == 0 and i != 0:
            print("------+-------+------")
        line = ""
        for j, val in enumerate(row):
            if j % 3 == 0 and j != 0:
                line += "| "
            line += str(val) + " "
        print(line.strip())
