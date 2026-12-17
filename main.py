# -*- coding: utf-8 -*-

import pygame
import engine
import ai
import math

WIDTH = HEIGHT = 512
DIMENSION = 8
SQ_SIZE = HEIGHT // DIMENSION
MAX_FPS = 15
LOG_MOVES = True
IMAGES = {}

# --- Single-player / Two-player mode switch -------------------------------
# PLAYER_ONE controls whether WHITE is a human. PLAYER_TWO controls whether
# BLACK is a human. Setting either to False hands that color's turns to the
# AI (ai.py) automatically — the game detects and switches between
# single-player and two-player mode purely based on these two flags, no
# other code needs to change.
#
#   PLAYER_ONE=True,  PLAYER_TWO=True   -> two-player (human vs human)
#   PLAYER_ONE=True,  PLAYER_TWO=False  -> single-player, you play White
#   PLAYER_ONE=False, PLAYER_TWO=True   -> single-player, you play Black
#   PLAYER_ONE=False, PLAYER_TWO=False  -> AI vs AI (auto-play / demo mode)
PLAYER_ONE = True
PLAYER_TWO = False


def load_images():
    pieces = ['wP', 'wR', 'wN', 'wB', 'wK', 'wQ', 'bP', 'bR', 'bN', 'bB', 'bK', 'bQ']
    for piece in pieces:
        IMAGES[piece] = pygame.transform.scale(pygame.image.load(f'images/{piece}.png'), (SQ_SIZE, SQ_SIZE))


def draw_board(screen):
    global colors
    colors = [pygame.Color('white'), (119, 148, 85)]

    for row in range(DIMENSION):
        for column in range(DIMENSION):
            color = colors[((row + column) % 2)]
            pygame.draw.rect(screen, color, pygame.Rect(column * SQ_SIZE, row * SQ_SIZE, SQ_SIZE, SQ_SIZE))


def draw_pieces(screen, board):
    for row in range(DIMENSION):
        for column in range(DIMENSION):
            piece = board[row][column]
            if piece != '--':
                screen.blit(IMAGES[piece], pygame.Rect(column * SQ_SIZE, row * SQ_SIZE, SQ_SIZE, SQ_SIZE))


def highlight_squares(screen, game_state, valid_moves, selected_square):
    if selected_square != ():
        row, column = selected_square

        if game_state.board[row][column][0] == ('w' if game_state.white_to_move else 'b'):
            shape = pygame.Surface((SQ_SIZE, SQ_SIZE))
            shape.set_alpha(100)
            shape.fill(pygame.Color('blue'))
            screen.blit(shape, (column * SQ_SIZE, row * SQ_SIZE))

            for move in valid_moves:
                if move.start_row == row and move.start_column == column:
                    if game_state.board[move.end_row][move.end_column] != '--':
                        shape.fill(pygame.Color('red'))
                        screen.blit(shape, (move.end_column * SQ_SIZE, move.end_row * SQ_SIZE))
                    else:
                        shape.fill(pygame.Color('yellow'))
                        screen.blit(shape, (move.end_column * SQ_SIZE, move.end_row * SQ_SIZE))


def draw_game_state(screen, game_state, valid_moves, selected_square):
    draw_board(screen)
    highlight_squares(screen, game_state, valid_moves, selected_square)
    draw_pieces(screen, game_state.board)


def animate_move(move, screen, board, clock):
    global colors
    delta_row = move.end_row - move.start_row
    delta_column = move.end_column - move.start_column
    frames_per_square = round(math.sqrt(abs(delta_row) ** 2 + abs(delta_column) ** 2))
    frames_per_square = (frames_per_square + (round(DIMENSION / 2) - frames_per_square) * 2) if (frames_per_square + (round(DIMENSION / 2) - frames_per_square) * 2) > 0 else 1
    frame_count = (abs(delta_row) + abs(delta_column)) * frames_per_square

    for frame in range(frame_count + 1):
        row, column = (move.start_row + delta_row * frame / frame_count, move.start_column + delta_column * frame / frame_count)
        draw_board(screen)
        draw_pieces(screen, board)
        color = colors[(move.end_row + move.end_column) % 2]
        end_square = pygame.Rect(move.end_column * SQ_SIZE, move.end_row * SQ_SIZE, SQ_SIZE, SQ_SIZE)
        pygame.draw.rect(screen, color, end_square)

        if move.piece_captured != '--':
            screen.blit(IMAGES[move.piece_captured], end_square)

        screen.blit(IMAGES[move.piece_moved], pygame.Rect(column * SQ_SIZE, row * SQ_SIZE, SQ_SIZE, SQ_SIZE))
        pygame.display.flip()
        clock.tick(60)


def main():
    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    screen.fill(pygame.Color('white'))

    game_state = engine.GameState()
    valid_moves = game_state.get_valid_moves()
    move_made = False
    load_images()
    running = True
    selected_square = ()
    player_clicks = []
    game_over = False

    while running:
        # Whose turn is it right now, and is that side a human or the AI?
        # This is recalculated every frame so switching PLAYER_ONE/PLAYER_TWO
        # (or the turn itself changing) is always reflected immediately.
        human_turn = (game_state.white_to_move and PLAYER_ONE) or \
                     (not game_state.white_to_move and PLAYER_TWO)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Clicks are only ever accepted for a human's own turn.
                # If it's the AI's turn, mouse input is ignored entirely,
                # so the player can't accidentally move the AI's pieces.
                if not game_over and human_turn:
                    location = pygame.mouse.get_pos()
                    column = location[0] // SQ_SIZE
                    row = location[1] // SQ_SIZE
                    piece = game_state.board[row][column]

                    if (len(player_clicks) == 0) and (
                            (piece == '--' or piece[0] == 'w' and not game_state.white_to_move) or (
                            piece[0] == 'b' and game_state.white_to_move)):
                        ...

                    elif selected_square == (row, column):
                        selected_square = ()
                        player_clicks = []

                    else:
                        selected_square = (row, column)
                        player_clicks.append(selected_square)

                    if len(player_clicks) == 2:
                        move = engine.Move(player_clicks[0], player_clicks[1], game_state.board)

                        for i in range(len(valid_moves)):
                            if move == valid_moves[i]:
                                if LOG_MOVES:
                                    print(f'MOVED: {move.get_chess_notation()}')

                                game_state.make_move(valid_moves[i])
                                move_made = True
                                selected_square = ()
                                player_clicks = []

                        if not move_made:
                            player_clicks = [selected_square]

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_z:
                    game_state.undo_move()
                    valid_moves = game_state.get_valid_moves()
                    move_made = False
                    game_over = False

                elif event.key == pygame.K_s:
                    pygame.image.save(screen, 'capture.jpeg')
                    print('Captured screen.')

                elif event.key == pygame.K_r:
                    game_state = engine.GameState()
                    valid_moves = game_state.get_valid_moves()
                    selected_square = ()
                    player_clicks = []
                    move_made = False
                    game_over = False

        # --- AI's turn -------------------------------------------------
        # If the game isn't over and it's not a human's turn, the AI picks
        # a move itself using the NegaMax + alpha-beta search, and plays
        # it exactly the same way a human move gets played: through
        # game_state.make_move(). Everything downstream (animation, valid
        # move regeneration, checkmate detection) doesn't know or care
        # whether the move came from a mouse click or from the AI.
        if not game_over and not human_turn:
            ai_move = ai.find_best_move_negamax_alpha_beta(game_state, valid_moves)
            if ai_move is None:
                ai_move = ai.find_random_move(valid_moves)

            if LOG_MOVES:
                print(f'AI MOVED: {ai_move.get_chess_notation()}')

            game_state.make_move(ai_move)
            move_made = True

        if move_made:
            if not game_state.move_log[-1].is_enpassant_move and not game_state.move_log[-1].is_castle_move:
                animate_move(game_state.move_log[-1], screen, game_state.board, clock)

            valid_moves = game_state.get_valid_moves()

            if game_state.checkmate:
                game_over = True
                if game_state.white_to_move:
                    print('Black wins by checkmate')
                else:
                    print('White wins by checkmate')

            elif game_state.stalemate:
                game_over = True
                print('Stalemate')

            move_made = False

        draw_game_state(screen, game_state, valid_moves, selected_square)
        clock.tick(MAX_FPS)
        pygame.display.flip()


if __name__ == '__main__':
    main()
