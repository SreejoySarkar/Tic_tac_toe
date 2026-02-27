import streamlit as st
import random
import sqlite3

# --- Database Setup ---
conn = sqlite3.connect('tictactoe.db', check_same_thread=False)
c = conn.cursor()

c.execute('''
    CREATE TABLE IF NOT EXISTS match_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        winner TEXT,
        game_mode TEXT
    )
''')
conn.commit()

# 1. Initialize session state variables
if 'board' not in st.session_state:
    st.session_state.board = [''] * 9
if 'current_player' not in st.session_state:
    st.session_state.current_player = 'X'
if 'winner' not in st.session_state:
    st.session_state.winner = None
if 'game_mode' not in st.session_state:
    st.session_state.game_mode = 'Player vs AI'
if 'ai_level' not in st.session_state:
    st.session_state.ai_level = 'Medium'
if 'game_over_processed' not in st.session_state:
    st.session_state.game_over_processed = False

# Helper to get the current custom names
def get_player_name(symbol):
    if symbol == 'X': return st.session_state.player_x_name
    if symbol == 'O': return st.session_state.player_o_name
    return symbol

# 2. Pure function to check for a winner
def check_winner_pure(b):
    win_combinations = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),
        (0, 3, 6), (1, 4, 7), (2, 5, 8),
        (0, 4, 8), (2, 4, 6)
    ]
    for i, j, k in win_combinations:
        if b[i] == b[j] == b[k] and b[i] != '':
            return b[i]
    if '' not in b:
        return 'Tie'
    return None

# 3. Minimax Algorithm for the "Hard" AI
def minimax(board, depth, is_maximizing):
    result = check_winner_pure(board)
    if result == 'O': return 10 - depth
    if result == 'X': return depth - 10
    if result == 'Tie': return 0

    empty_spots = [i for i, spot in enumerate(board) if spot == '']

    if is_maximizing:
        best_score = -float('inf')
        for i in empty_spots:
            board[i] = 'O'
            score = minimax(board, depth + 1, False)
            board[i] = ''
            best_score = max(score, best_score)
        return best_score
    else:
        best_score = float('inf')
        for i in empty_spots:
            board[i] = 'X'
            score = minimax(board, depth + 1, True)
            board[i] = ''
            best_score = min(score, best_score)
        return best_score

# 4. Main AI logic handler
def ai_move():
    board = st.session_state.board
    level = st.session_state.ai_level
    empty_spots = [i for i, spot in enumerate(board) if spot == '']
    
    if not empty_spots: return
    move = None

    if level == 'Easy':
        move = random.choice(empty_spots)
        
    elif level == 'Medium':
        for i in empty_spots:
            board[i] = 'O'
            if check_winner_pure(board) == 'O': move = i
            board[i] = ''
            if move is not None: break
        
        if move is None:
            for i in empty_spots:
                board[i] = 'X'
                if check_winner_pure(board) == 'X': move = i
                board[i] = ''
                if move is not None: break
        
        if move is None:
            move = random.choice(empty_spots)

    elif level == 'Hard':
        best_score = -float('inf')
        for i in empty_spots:
            board[i] = 'O'
            score = minimax(board, 0, False)
            board[i] = ''
            if score > best_score:
                best_score = score
                move = i

    if move is not None:
        st.session_state.board[move] = 'O'
        st.session_state.winner = check_winner_pure(st.session_state.board)

# 5. Handle user clicks
def handle_click(index):
    if st.session_state.board[index] == '' and st.session_state.winner is None:
        current = st.session_state.current_player
        st.session_state.board[index] = current
        st.session_state.winner = check_winner_pure(st.session_state.board)
        
        if st.session_state.winner is None:
            if st.session_state.game_mode == 'Player vs AI':
                ai_move()
            else:
                st.session_state.current_player = 'O' if current == 'X' else 'X'

# 6. Reset game function
def reset_game():
    st.session_state.board = [''] * 9
    st.session_state.current_player = 'X'
    st.session_state.winner = None
    st.session_state.game_over_processed = False

# --- UI Setup ---
st.title("Tic-Tac-Toe ULTIMATE")
# --- Custom CSS to force a 3x3 grid on mobile ---
st.markdown("""
    <style>
        /* Force the horizontal block to stay as a row */
        [data-testid="stHorizontalBlock"] {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
        }
        /* Force each column to take up exactly 1/3 of the space */
        [data-testid="column"] {
            width: 33.33% !important;
            flex: 1 1 33.33% !important;
            min-width: 0 !important;
        }
    </style>
""", unsafe_allow_html=True)
# --- Sidebar: Settings & Leaderboard ---
with st.sidebar:
    st.header("⚙️ Players")
    # Custom Name Inputs
    st.session_state.player_x_name = st.text_input("Player 1 (X) Name:", value="Sreejoy")
    
    if st.session_state.game_mode == 'Player vs Player':
        st.session_state.player_o_name = st.text_input("Player 2 (O) Name:", value="Player 2")
    else:
        # If playing AI, lock the Player 2 name to the AI's difficulty
        st.session_state.player_o_name = f"AI ({st.session_state.ai_level})"
        st.text_input("Player 2 (O) Name:", value=st.session_state.player_o_name, disabled=True)

    st.divider()

    st.header("🏆 Leaderboard")
    c.execute("""
        SELECT winner, COUNT(*) as total_wins 
        FROM match_history 
        WHERE winner != 'Tie' 
        GROUP BY winner 
        ORDER BY total_wins DESC
    """)
    leaderboard_data = c.fetchall()
    
    if leaderboard_data:
        for row in leaderboard_data:
            st.write(f"**{row[0]}**: {row[1]} wins")
    else:
        st.write("No wins recorded yet!")
        
    if st.button("Clear Leaderboard"):
        c.execute("DELETE FROM match_history")
        conn.commit()
        st.rerun()

# Game Mode and Difficulty Selectors
col1, col2 = st.columns(2)
with col1:
    new_mode = st.selectbox("Game Mode:", ['Player vs AI', 'Player vs Player'])
with col2:
    if new_mode == 'Player vs AI':
        new_level = st.selectbox("AI Difficulty:", ['Easy', 'Medium', 'Hard'], index=['Easy', 'Medium', 'Hard'].index(st.session_state.ai_level))
    else:
        new_level = st.session_state.ai_level

if new_mode != st.session_state.game_mode or new_level != st.session_state.ai_level:
    st.session_state.game_mode = new_mode
    st.session_state.ai_level = new_level
    reset_game()
    st.rerun()

# Display Status & Handle SQL Database Insertion
st.write("---")
if st.session_state.winner:
    if not st.session_state.game_over_processed:
        # Insert the CUSTOM NAME into the database instead of 'X' or 'O'
        actual_winner_name = get_player_name(st.session_state.winner)
        
        c.execute("INSERT INTO match_history (winner, game_mode) VALUES (?, ?)", 
                  (actual_winner_name, st.session_state.game_mode))
        conn.commit()
        st.session_state.game_over_processed = True
        
        if st.session_state.winner != 'Tie':
            st.balloons()

    if st.session_state.winner == 'Tie':
        st.warning("It's a Tie! 🤝")
    else:
        winning_name = get_player_name(st.session_state.winner)
        st.success(f"**{winning_name}** wins! 🎉")
else:
    current_name = get_player_name(st.session_state.current_player)
    st.write(f"Current Turn: **{current_name}** ({st.session_state.current_player})")

# Draw the 3x3 board
for row in range(3):
    cols = st.columns(3)
    for col in range(3):
        index = row * 3 + col 
        button_label = st.session_state.board[index] if st.session_state.board[index] != '' else ' '
        
        cols[col].button(
            button_label, 
            key=f"btn_{index}", 
            on_click=handle_click, 
            args=(index,), 
            use_container_width=True
        )

# Reset button
st.write("---")
if st.button("Play Again", type="primary"):
    reset_game()

    st.rerun()
