# Chess-Engine

This is a Python implementation of the classic game of Chess. You can play against the computer (NegaMax with alpha-beta pruning) or another person.

## Features

- Move validation: The game enforces the rules of chess, ensuring that players can only make legal moves.
- Checkmate detection: The game detects when a player's king is in checkmate, resulting in the end of the game.
- Draws: stalemate, threefold repetition, the fifty-move rule and insufficient material end the game.
- Castling: Players can perform the castling move, a special move in chess that involves the king and a rook.
- Promotion: When a pawn reaches the opposite end of the board, it can be promoted to a more powerful piece (Currently Queen).

## Getting Started

1. Clone the repository: `git clone https://github.com/Sathvika1809/chess-game.git`
2. Navigate to the project directory: `cd chess-game`
3. Run the game: `python main.py` (needs `pip install pygame`)
4. Run the tests: `python test_engine.py`

## How to Play

1. The game starts with the white player making the first move.
2. Players take turns clicking a piece and then its destination square.
3. The game will validate the move and update the board accordingly.
4. Continue taking turns until checkmate or a draw.
5. Use the side panel to choose the mode (vs computer or 2 players), your colour and the difficulty.
6. Keys: `Z` undo, `R` new game, `M` switch mode, `F` flip board, `S` screenshot. The starting mode and colour are set by `START_VS_COMPUTER` and `START_AS_WHITE` in `main.py`.