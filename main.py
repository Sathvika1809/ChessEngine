# -*- coding: utf-8 -*-

import math
import os

import pygame

import ai
import engine

# --- Layout -----------------------------------------------------------------
BOARD_SIZE = 512
DIMENSION = 8
SQ_SIZE = BOARD_SIZE // DIMENSION
PANEL_WIDTH = 260
WIDTH = BOARD_SIZE + PANEL_WIDTH
HEIGHT = BOARD_SIZE
MAX_FPS = 30
LOG_MOVES = True
IMAGES = {}

# --- Starting options (all of these can be changed from the side panel) -----
START_VS_COMPUTER = True      # False = two human players
START_AS_WHITE = True         # which colour you play against the computer
# (label, search depth). Depth 3 was the original strength.
DIFFICULTIES = [('Easy', 1), ('Medium', 2), ('Hard', 3)]

# --- Colours ----------------------------------------------------------------
LIGHT_SQ = (238, 238, 210)
DARK_SQ = (118, 150, 86)
PANEL_BG = (38, 37, 34)
DIVIDER = (62, 60, 56)
TEXT = (232, 232, 232)
MUTED = (140, 140, 140)
ACCENT = (129, 182, 76)
ACCENT_HOVER = (150, 200, 96)
BTN = (59, 57, 54)
BTN_HOVER = (80, 78, 73)
BTN_OFF = (46, 45, 42)
RED_TEXT = (240, 100, 90)


def load_images():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images')
    for piece in ['wP', 'wR', 'wN', 'wB', 'wK', 'wQ', 'bP', 'bR', 'bN', 'bB', 'bK', 'bQ']:
        # The pawn files may be named wP.png or wp.png depending on the checkout.
        for name in (piece, piece.replace('P', 'p')):
            path = os.path.join(base, name + '.png')
            if os.path.exists(path):
                image = pygame.image.load(path).convert_alpha()
                IMAGES[piece] = pygame.transform.smoothscale(image, (SQ_SIZE, SQ_SIZE))
                break
        else:
            raise FileNotFoundError(f'No image found for {piece} in {base}')


def make_font(size, bold=False, mono=False):
    names = 'consolas,couriernew,dejavusansmono,monospace' if mono else 'segoeui,helveticaneue,arial,dejavusans'
    return pygame.font.SysFont(names, size, bold=bold)


def format_move(move):
    """Human readable move, e.g. e2-e4, Ng1-f3, Qd1xh5, O-O, e7-e8=Q."""
    if move.is_castle_move:
        return 'O-O' if move.end_column - move.start_column == 2 else 'O-O-O'
    squares = move.get_chess_notation()
    letter = '' if move.piece_moved[1] == 'P' else move.piece_moved[1]
    separator = 'x' if move.piece_captured != '--' else '-'
    text = f'{letter}{squares[:2]}{separator}{squares[2:]}'
    if move.is_pawn_promotion:
        text += '=Q'
    return text


class Button:
    def __init__(self, rect, label, on_click, selected=None, enabled=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self._selected = selected
        self._enabled = enabled

    @property
    def is_enabled(self):
        return self._enabled() if self._enabled else True

    @property
    def is_selected(self):
        return self._selected() if self._selected else False

    def draw(self, screen, font, mouse_pos):
        """Draws the button and returns True if the mouse is hovering over it."""
        hover = self.is_enabled and self.rect.collidepoint(mouse_pos)
        if not self.is_enabled:
            background, foreground = BTN_OFF, (100, 100, 100)
        elif self.is_selected:
            background, foreground = (ACCENT_HOVER if hover else ACCENT), (255, 255, 255)
        else:
            background, foreground = (BTN_HOVER if hover else BTN), TEXT
        pygame.draw.rect(screen, background, self.rect, border_radius=8)
        label = font.render(self.label, True, foreground)
        screen.blit(label, label.get_rect(center=self.rect.center))
        return hover


class ChessApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption('Chess')
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        load_images()

        self.f_title = make_font(36, bold=True)
        self.f_status = make_font(22, bold=True)
        self.f_label = make_font(15, bold=True)
        self.f_button = make_font(18, bold=True)
        self.f_moves = make_font(18, mono=True)
        self.f_coord = make_font(13, bold=True)
        self.f_banner = make_font(38, bold=True)
        self.f_small = make_font(18)

        # Semi-transparent overlays, built once.
        self.tint_last = self.make_tint((246, 246, 105, 120))
        self.tint_select = self.make_tint((20, 85, 200, 110))
        self.tint_check = self.make_tint((220, 30, 30, 150))
        self.tint_mate = self.make_tint((220, 30, 30, 255))
        self.dot = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
        pygame.draw.circle(self.dot, (0, 0, 0, 60), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 6)
        self.ring = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
        pygame.draw.circle(self.ring, (0, 0, 0, 60), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 2, 6)

        # Options
        self.vs_computer = START_VS_COMPUTER
        self.human_white = START_AS_WHITE
        self.flipped = not START_AS_WHITE
        self.difficulty = next((i for i, (_, depth) in enumerate(DIFFICULTIES) if depth == ai.DEPTH), 1)
        self.apply_difficulty()

        self.hand_cursor = False
        self.buttons = self.build_buttons()
        self.new_game()

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    @staticmethod
    def make_tint(rgba):
        surface = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
        surface.fill(rgba)
        return surface

    def build_buttons(self):
        x = BOARD_SIZE + 16
        half, third = 110, 72
        gap = 8
        vs = lambda: self.vs_computer

        buttons = [
            Button((x, 122, half, 34), 'Vs Computer', lambda: self.set_mode(True),
                   selected=lambda: self.vs_computer),
            Button((x + half + gap, 122, half, 34), '2 Players', lambda: self.set_mode(False),
                   selected=lambda: not self.vs_computer),
            Button((x, 186, half, 34), 'White', lambda: self.set_color(True),
                   selected=lambda: self.human_white, enabled=vs),
            Button((x + half + gap, 186, half, 34), 'Black', lambda: self.set_color(False),
                   selected=lambda: not self.human_white, enabled=vs),
        ]
        for i, (name, _) in enumerate(DIFFICULTIES):
            buttons.append(Button((x + i * (third + 6), 250, third, 34), name,
                                  lambda i=i: self.set_difficulty(i),
                                  selected=lambda i=i: self.difficulty == i, enabled=vs))
        buttons += [
            Button((x, 300, half, 34), 'New game', self.new_game),
            Button((x + half + gap, 300, half, 34), 'Undo', self.undo),
            Button((x, 342, half, 34), 'Flip board', self.flip_board),
            Button((x + half + gap, 342, half, 34), 'Screenshot', self.screenshot),
        ]
        return buttons

    # ------------------------------------------------------------------
    # Game state and options
    # ------------------------------------------------------------------
    def new_game(self):
        self.game = engine.GameState()
        self.valid_moves = self.game.get_valid_moves()
        self.selected = ()
        self.move_made = False
        self.game_over = False
        self.game_over_text = ''
        self.thinking = False

    def is_human(self, white):
        """Is the given colour controlled by a person right now?"""
        return (not self.vs_computer) or (white == self.human_white)

    def apply_difficulty(self):
        ai.DEPTH = DIFFICULTIES[self.difficulty][1]

    def set_mode(self, vs_computer):
        self.vs_computer = vs_computer
        if vs_computer:
            self.flipped = not self.human_white
        self.selected = ()

    def set_color(self, white):
        self.human_white = white
        self.flipped = not white
        self.new_game()

    def set_difficulty(self, index):
        self.difficulty = index
        self.apply_difficulty()

    def flip_board(self):
        self.flipped = not self.flipped

    def undo(self):
        self.game.undo_move()
        # Against the computer, also take back its reply so it is your turn again.
        if self.vs_computer and not self.is_human(self.game.white_to_move):
            self.game.undo_move()
        self.selected = ()
        self.valid_moves = self.game.get_valid_moves()
        self.move_made = False
        self.game_over = False
        self.game_over_text = ''

    def screenshot(self):
        pygame.image.save(self.screen.subsurface((0, 0, BOARD_SIZE, BOARD_SIZE)), 'capture.jpeg')
        print('Captured screen.')

    def orient(self, row, column):
        """Board coordinates <-> screen coordinates (the same function both ways)."""
        return (7 - row, 7 - column) if self.flipped else (row, column)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def handle_click(self, pos):
        for button in self.buttons:
            if button.rect.collidepoint(pos) and button.is_enabled:
                button.on_click()
                return
        if pos[0] < BOARD_SIZE and not self.game_over and self.is_human(self.game.white_to_move):
            self.handle_board_click(pos)

    def handle_board_click(self, pos):
        row, column = self.orient(pos[1] // SQ_SIZE, pos[0] // SQ_SIZE)
        turn = 'w' if self.game.white_to_move else 'b'
        piece = self.game.board[row][column]

        if self.selected == (row, column):
            self.selected = ()
        elif piece[0] == turn:
            self.selected = (row, column)
        elif self.selected:
            attempt = engine.Move(self.selected, (row, column), self.game.board)
            for move in self.valid_moves:
                if move == attempt:
                    if LOG_MOVES:
                        print(f'MOVED: {move.get_chess_notation()}')
                    self.game.make_move(move)
                    self.move_made = True
                    break
            self.selected = ()

    def handle_key(self, key):
        if key == pygame.K_z:
            self.undo()
        elif key == pygame.K_r:
            self.new_game()
        elif key == pygame.K_s:
            self.screenshot()
        elif key == pygame.K_m:
            self.set_mode(not self.vs_computer)
        elif key == pygame.K_f:
            self.flip_board()

    # ------------------------------------------------------------------
    # Turn handling
    # ------------------------------------------------------------------
    def after_move(self):
        """Animate the move just made, refresh legal moves, detect the end of the game."""
        last = self.game.move_log[-1]
        if not (last.is_enpassant_move or last.is_castle_move):
            self.animate(last)

        self.valid_moves = self.game.get_valid_moves()
        if self.game.checkmate:
            self.game_over = True
            winner = 'Black' if self.game.white_to_move else 'White'
            self.game_over_text = f'{winner} wins by checkmate'
            print(self.game_over_text)
        elif self.game.stalemate:
            self.game_over = True
            self.game_over_text = 'Stalemate - draw'
            print('Stalemate')
        else:
            reason = self.game.draw_reason()
            if reason:
                self.game_over = True
                self.game_over_text = f'Draw - {reason}'
                print(self.game_over_text)
        self.move_made = False

    def ai_turn(self):
        self.thinking = True
        self.draw()  # show the human's move and "thinking" before the search blocks
        pygame.event.pump()
        move = ai.find_best_move_negamax_alpha_beta(self.game, self.valid_moves)
        if move is None:
            move = ai.find_random_move(self.valid_moves)
        self.thinking = False
        if LOG_MOVES:
            print(f'AI MOVED: {move.get_chess_notation()}')
        self.game.make_move(move)
        self.move_made = True
        self.after_move()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)

            # Bookkeeping always runs BEFORE the AI so it searches fresh legal moves.
            if self.move_made:
                self.after_move()
            if not self.game_over and not self.is_human(self.game.white_to_move):
                self.ai_turn()

            self.draw()
            self.clock.tick(MAX_FPS)
        pygame.quit()

    # ------------------------------------------------------------------
    # Drawing: board
    # ------------------------------------------------------------------
    def draw_board_squares(self):
        for r in range(DIMENSION):
            for c in range(DIMENSION):
                color = LIGHT_SQ if (r + c) % 2 == 0 else DARK_SQ
                pygame.draw.rect(self.screen, color, (c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))

    def draw_pieces(self):
        for row in range(DIMENSION):
            for column in range(DIMENSION):
                piece = self.game.board[row][column]
                if piece != '--':
                    r, c = self.orient(row, column)
                    self.screen.blit(IMAGES[piece], (c * SQ_SIZE, r * SQ_SIZE))

    def tint(self, square, surface):
        r, c = self.orient(*square)
        self.screen.blit(surface, (c * SQ_SIZE, r * SQ_SIZE))

    def draw_highlights(self):
        game = self.game
        if game.move_log:
            last = game.move_log[-1]
            self.tint((last.start_row, last.start_column), self.tint_last)
            self.tint((last.end_row, last.end_column), self.tint_last)
        if game.in_check():
            king = game.white_king_location if game.white_to_move else game.black_king_location
            self.tint(king, self.tint_mate if game.checkmate else self.tint_check)
        if self.selected:
            self.tint(self.selected, self.tint_select)

    def draw_hints(self):
        """Dots on empty target squares, rings on captures."""
        if not self.selected or self.game_over:
            return
        for move in self.valid_moves:
            if (move.start_row, move.start_column) == self.selected:
                capture = self.game.board[move.end_row][move.end_column] != '--' or move.is_enpassant_move
                r, c = self.orient(move.end_row, move.end_column)
                self.screen.blit(self.ring if capture else self.dot, (c * SQ_SIZE, r * SQ_SIZE))

    def draw_coordinates(self):
        for r in range(DIMENSION):
            for c in range(DIMENSION):
                row, column = self.orient(r, c)
                color = DARK_SQ if (r + c) % 2 == 0 else LIGHT_SQ
                if c == 0:
                    self.screen.blit(self.f_coord.render(str(8 - row), True, color), (3, r * SQ_SIZE + 2))
                if r == DIMENSION - 1:
                    label = self.f_coord.render('abcdefgh'[column], True, color)
                    self.screen.blit(label, (c * SQ_SIZE + SQ_SIZE - label.get_width() - 4,
                                             r * SQ_SIZE + SQ_SIZE - label.get_height() - 2))

    def draw_banner(self):
        width, height = 440, 100
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(surface, (20, 20, 20, 228), surface.get_rect(), border_radius=16)
        title = self.f_banner.render(self.game_over_text, True, (255, 255, 255))
        surface.blit(title, title.get_rect(center=(width // 2, 38)))
        hint = self.f_small.render('Press R for a new game, or Z to undo', True, (190, 190, 190))
        surface.blit(hint, hint.get_rect(center=(width // 2, 76)))

        # Keep the red checkmated king visible: put the banner on the far side of it.
        if self.game.checkmate:
            king = self.game.white_king_location if self.game.white_to_move else self.game.black_king_location
            king_row = self.orient(*king)[0]
            y = 16 if king_row >= 4 else BOARD_SIZE - height - 16
        else:
            y = (BOARD_SIZE - height) // 2
        self.screen.blit(surface, ((BOARD_SIZE - width) // 2, y))

    def animate(self, move):
        start_r, start_c = self.orient(move.start_row, move.start_column)
        end_r, end_c = self.orient(move.end_row, move.end_column)
        frames = max(8, int(math.hypot(end_r - start_r, end_c - start_c) * 4))
        end_rect = pygame.Rect(end_c * SQ_SIZE, end_r * SQ_SIZE, SQ_SIZE, SQ_SIZE)
        end_color = LIGHT_SQ if (end_r + end_c) % 2 == 0 else DARK_SQ

        for frame in range(1, frames + 1):
            t = frame / frames
            r = start_r + (end_r - start_r) * t
            c = start_c + (end_c - start_c) * t
            self.draw_board_squares()
            self.draw_pieces()
            pygame.draw.rect(self.screen, end_color, end_rect)
            if move.piece_captured != '--':
                self.screen.blit(IMAGES[move.piece_captured], end_rect)
            self.screen.blit(IMAGES[move.piece_moved], (c * SQ_SIZE, r * SQ_SIZE))
            pygame.display.flip()
            pygame.event.pump()
            self.clock.tick(60)

    # ------------------------------------------------------------------
    # Drawing: side panel
    # ------------------------------------------------------------------
    def status(self):
        game = self.game
        if self.game_over:
            if game.checkmate:
                winner = 'Black' if game.white_to_move else 'White'
                return f'Checkmate! {winner} wins', RED_TEXT
            return self.game_over_text, RED_TEXT
        if self.thinking:
            return 'Computer thinking...', ACCENT
        side = 'White' if game.white_to_move else 'Black'
        if game.in_check():
            return f'{side} is in check!', RED_TEXT
        return f'{side} to move', TEXT

    def move_lines(self):
        log = self.game.move_log
        pairs = [log[i:i + 2] for i in range(0, len(log), 2)]
        lines = []
        for index in range(max(0, len(pairs) - 5), len(pairs)):
            white = format_move(pairs[index][0])
            black = format_move(pairs[index][1]) if len(pairs[index]) > 1 else ''
            lines.append(f'{index + 1:>2}. {white:<9}{black}')
        return lines

    def draw_panel(self):
        x = BOARD_SIZE + 16
        content_width = PANEL_WIDTH - 32
        pygame.draw.rect(self.screen, PANEL_BG, (BOARD_SIZE, 0, PANEL_WIDTH, HEIGHT))

        self.screen.blit(self.f_title.render('CHESS', True, TEXT), (x, 10))

        text, color = self.status()
        surface = self.f_status.render(text, True, color)
        if surface.get_width() > content_width:
            surface = pygame.transform.smoothscale(
                surface, (content_width, int(surface.get_height() * content_width / surface.get_width())))
        self.screen.blit(surface, (x, 60))

        for y in (94, 382):
            pygame.draw.line(self.screen, DIVIDER, (x, y), (x + content_width, y))
        for label, y in (('MODE', 104), ('PLAY AS', 168), ('DIFFICULTY', 232), ('MOVES', 390)):
            self.screen.blit(self.f_label.render(label, True, MUTED), (x, y))

        mouse = pygame.mouse.get_pos()
        hovering = False
        for button in self.buttons:
            if button.draw(self.screen, self.f_button, mouse):
                hovering = True
        if hovering != self.hand_cursor:
            self.hand_cursor = hovering
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hovering else pygame.SYSTEM_CURSOR_ARROW)
            except Exception:
                pass

        for i, line in enumerate(self.move_lines()):
            self.screen.blit(self.f_moves.render(line, True, TEXT), (x, 412 + i * 19))

    def draw(self):
        self.draw_board_squares()
        self.draw_highlights()
        self.draw_pieces()
        self.draw_hints()
        self.draw_coordinates()
        if self.game_over:
            self.draw_banner()
        self.draw_panel()
        pygame.display.flip()


def main():
    ChessApp().run()


if __name__ == '__main__':
    main()