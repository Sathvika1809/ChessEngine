"""Benchmark for engine.py + ai.py. Put next to them and run:  python benchmark.py"""
import random
import time

import ai
import engine

KIWIPETE = 'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -'
ENDGAME = '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -'
START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -'

# Published perft counts: the number of legal move sequences at each depth.
PERFT = [('start', START, [20, 400, 8902]),
         ('kiwipete', KIWIPETE, [48, 2039, 97862]),
         ('endgame', ENDGAME, [14, 191, 2812, 43238])]


def load(fen):
    g = engine.GameState()
    placement, side, castling = fen.split()[:3]
    g.board = []
    for r, rank in enumerate(placement.split('/')):
        row = []
        for ch in rank:
            if ch.isdigit():
                row += ['--'] * int(ch)
                continue
            piece = ('w' if ch.isupper() else 'b') + ch.upper()
            if piece == 'wK':
                g.white_king_location = (r, len(row))
            elif piece == 'bK':
                g.black_king_location = (r, len(row))
            row.append(piece)
        g.board.append(row)
    g.white_to_move = side == 'w'
    flags = ['K' in castling, 'k' in castling, 'Q' in castling, 'q' in castling]
    g.current_castling_rights = engine.CastleRights(*flags)
    g.castle_rights_log = [engine.CastleRights(*flags)]
    return g


def perft(g, depth):
    if depth == 0:
        return 1
    total = 0
    for move in g.get_valid_moves():
        g.make_move(move)
        total += perft(g, depth - 1)
        g.undo_move()
    return total


print('1) Correctness and move generation speed')
for name, fen, expected in PERFT:
    for depth, want in enumerate(expected, 1):
        g = load(fen)
        start = time.perf_counter()
        got = perft(g, depth)
        secs = time.perf_counter() - start
        print(f'   {name:9} depth {depth}: {got:>6} {"OK" if got == want else "FAIL"}'
              f'  {secs:6.2f}s  {got / secs:>8.0f} nodes/s')

print('2) AI time per move')
for name, fen in [('start', START), ('kiwipete', KIWIPETE)]:
    random.seed(1)  # fixed seed so before/after runs are comparable
    g = load(fen)
    moves = g.get_valid_moves()
    start = time.perf_counter()
    ai.find_best_move_negamax_alpha_beta(g, moves)
    print(f'   {name:9} depth {ai.DEPTH}: {time.perf_counter() - start:6.2f}s')