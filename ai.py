# -*- coding: utf-8 -*-
"""
ai.py — Computer opponent logic for the chess engine.

This file is completely separate from engine.py's rule-enforcement job.
engine.py answers "what moves are legal right now?" — this file answers
"given the legal moves, which one should the computer play?"

Three strategies are implemented, in increasing order of strength:
    1. Random move            (baseline / fallback)
    2. Greedy (1-ply)         — picks the move with the best immediate
                                 material outcome, no lookahead.
    3. NegaMax + Alpha-Beta   — searches several moves ahead, assuming
                                 the opponent always plays their best
                                 reply, and prunes branches that can't
                                 possibly affect the final decision.
"""

import math
import random

# Standard material values. King is not scored directly — checkmate is
# handled as a special, very large score instead.
PIECE_SCORE = {'K': 0, 'Q': 9, 'R': 5, 'B': 3, 'N': 3, 'P': 1}

CHECKMATE = 1000
STALEMATE = 0

# How many moves ahead NegaMax searches. Higher = stronger but slower.
# Depth 3 is a reasonable balance for a pure-Python engine with no move
# ordering / transposition tables.
DEPTH = 3


def find_random_move(valid_moves):
    """Baseline fallback: pick any legal move with no evaluation at all."""
    return valid_moves[random.randint(0, len(valid_moves) - 1)]


def score_material(board):
    """
    Adds up material on the board from White's perspective:
    positive = White is ahead in material, negative = Black is ahead.
    This is the "how good does this position look" building block used
    by every strategy below.
    """
    score = 0
    for row in board:
        for square in row:
            if square == '--':
                continue
            piece_value = PIECE_SCORE[square[1]]
            if square[0] == 'w':
                score += piece_value
            else:
                score -= piece_value
    return score


def score_board(game_state):
    """
    Full position evaluation from White's perspective, including
    game-ending conditions. This is what the search functions below
    are trying to maximize (for White) / minimize (for Black).
    """
    if game_state.checkmate:
        if game_state.white_to_move:
            return -CHECKMATE   # White has been checkmated -> bad for White
        else:
            return CHECKMATE    # Black has been checkmated -> good for White
    elif game_state.stalemate:
        return STALEMATE

    return score_material(game_state.board)


# ---------------------------------------------------------------------
# 1. GREEDY ALGORITHM — one move deep, no lookahead
# ---------------------------------------------------------------------
def find_greedy_move(game_state, valid_moves):
    """
    For every legal move, actually plays it, looks at the resulting
    material score, then undoes it — exactly the same "try it, check,
    put it back" pattern the rules engine uses for legality testing,
    just repurposed here to compare outcomes instead of checking safety.

    Picks whichever single move leads to the best immediate material
    result for the side to move. It has no concept of what happens
    *after* the opponent replies — that's exactly what makes it greedy,
    and exactly what NegaMax below fixes.
    """
    turn_multiplier = 1 if game_state.white_to_move else -1
    best_score = -CHECKMATE
    best_move = None

    # Shuffle so that among equally-good moves, the choice isn't
    # deterministic/robotic every single game.
    shuffled_moves = valid_moves[:]
    random.shuffle(shuffled_moves)

    for move in shuffled_moves:
        game_state.make_move(move)
        # score_board is always from White's perspective, so flip it
        # to "goodness for the side who just moved" using the multiplier.
        score = turn_multiplier * score_material(game_state.board)
        game_state.undo_move()

        if score > best_score:
            best_score = score
            best_move = move

    return best_move if best_move is not None else find_random_move(valid_moves)


# ---------------------------------------------------------------------
# 2. NEGAMAX WITH ALPHA-BETA PRUNING — several moves deep
# ---------------------------------------------------------------------
def find_best_move_negamax_alpha_beta(game_state, valid_moves):
    """
    Public entry point. Kicks off a depth-limited NegaMax search with
    alpha-beta pruning and returns the best move found for the side
    currently to move.
    """
    global next_move
    next_move = None
    random.shuffle(valid_moves)  # avoid always picking the first equally-good move
    turn_multiplier = 1 if game_state.white_to_move else -1
    _negamax_alpha_beta(
        game_state, valid_moves, DEPTH,
        -math.inf, math.inf, turn_multiplier
    )
    return next_move if next_move is not None else find_random_move(valid_moves)


def _negamax_alpha_beta(game_state, valid_moves, depth, alpha, beta, turn_multiplier):
    """
    NegaMax: a compact way of writing minimax. Instead of separate
    "maximize for White" / "minimize for Black" branches, every call
    just maximizes from the current mover's own point of view, and the
    score is negated (flipped) each time we recurse into the opponent's
    reply — because a good outcome for them is, by definition, a bad
    outcome for us.

    Alpha-beta pruning: alpha is the best score the current side can
    already guarantee; beta is the best score the opponent can already
    guarantee from further up the tree. If at any point we find a move
    so good that it exceeds what the opponent would ever allow us to
    reach (score >= beta), we stop looking at this branch's remaining
    moves entirely — a sufficiently smart opponent would simply never
    let the game reach this branch, so evaluating it further is wasted
    work. This produces the exact same final decision as plain minimax,
    just faster.
    """
    global next_move

    # No legal moves means checkmate or stalemate; score_board tells them apart.
    if depth == 0 or not valid_moves:
        if game_state.checkmate:
            # The side to move is mated. Remaining depth is larger for quicker
            # mates, so the winner prefers them and the loser delays.
            return -(CHECKMATE + depth)
        return turn_multiplier * score_board(game_state)

    # Move ordering: no special ordering here for simplicity/readability,
    # though in a stronger engine sorting captures first improves pruning.
    max_score = -math.inf

    for move in valid_moves:
        game_state.make_move(move)
        next_moves = game_state.get_valid_moves()

        score = -_negamax_alpha_beta(
            game_state, next_moves, depth - 1,
            -beta, -alpha, -turn_multiplier
        )

        game_state.undo_move()

        if score > max_score:
            max_score = score
            if depth == DEPTH:
                # Only the top-level call actually records the move to play;
                # deeper recursive calls only care about the resulting score.
                next_move = move

        alpha = max(alpha, max_score)
        if alpha >= beta:
            # Prune: the opponent already has a better alternative
            # elsewhere in the tree, so they'd never let this branch happen.
            break

    return max_score