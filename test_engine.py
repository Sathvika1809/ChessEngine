import unittest

import ai
import engine


def from_fen(fen):
    """Build a GameState from the first four fields of a FEN string."""
    placement, turn, castling, ep = fen.split()[:4]
    game = engine.GameState()
    game.board = []
    for rank in placement.split('/'):
        row = []
        for ch in rank:
            if ch.isdigit():
                row += ['--'] * int(ch)
            else:
                row.append(('w' if ch.isupper() else 'b') + ch.upper())
        game.board.append(row)
    for r, row in enumerate(game.board):
        for c, piece in enumerate(row):
            if piece == 'wK':
                game.white_king_location = (r, c)
            elif piece == 'bK':
                game.black_king_location = (r, c)
    game.white_to_move = turn == 'w'
    rights = ['K' in castling, 'k' in castling, 'Q' in castling, 'q' in castling]
    game.current_castling_rights = engine.CastleRights(*rights)
    game.castle_rights_log = [engine.CastleRights(*rights)]
    if ep != '-':
        game.enpassant_possible = (8 - int(ep[1]), 'abcdefgh'.index(ep[0]))
    game.enpassant_log = [game.enpassant_possible]
    return game


def perft(game, depth):
    if depth == 0:
        return 1
    total = 0
    for move in game.get_valid_moves():
        game.make_move(move)
        total += perft(game, depth - 1)
        game.undo_move()
    return total


class EngineTests(unittest.TestCase):
    def check_perft(self, fen, expected):
        for depth, count in enumerate(expected, 1):
            self.assertEqual(perft(from_fen(fen), depth), count, f'depth {depth}')

    def test_perft_start(self):
        self.check_perft('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -', [20, 400, 8902])

    def test_perft_castling_and_pins(self):
        self.check_perft('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', [48, 2039, 97862])

    def test_perft_en_passant(self):
        self.check_perft('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -', [14, 191, 2812, 43238])

    def test_no_castling_through_pawn_attack(self):
        game = from_fen('4k3/8/8/8/8/8/4p3/4K2R w K -')
        self.assertFalse(any(m.is_castle_move for m in game.get_valid_moves()))

    def test_undo_restores_en_passant(self):
        game = from_fen('4k3/8/8/3pP3/8/8/8/4K3 w - d6')
        game.make_move(game.get_valid_moves()[0])
        game.undo_move()
        self.assertEqual(game.enpassant_possible, (2, 3))

    def test_stalemate_scores_zero(self):
        game = from_fen('k7/8/1Q6/8/8/8/8/7K b - -')
        moves = game.get_valid_moves()
        self.assertEqual(ai._negamax_alpha_beta(game, moves, 1, -1000, 1000, -1), 0)


if __name__ == '__main__':
    unittest.main()