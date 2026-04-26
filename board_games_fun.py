# functions supporting tictac project 
import numpy as np
import pdb

# -----------------------------------------------------------
# Board games classes (tic-tac-toe, gomoku, renju, connect4, checkers, chess, ...)

# tic-tac-toe  first movement by player 1 - cross, second by player 2 - circle
# each board with 3x3 cells represents state , each cell can be empty (0), contain x (1) or contain o (2)
# e.g. for board A = [[0,2,0],[0,1,0], [0,0,0]]:
#          _ o _
#     A =  _ x _
#          _ _ _
class Tictactoe:
    def __init__(self):
        self.initial_board_name = 'Tictactoe'
        pass

    def initial_state(self):
        return np.array([[0,0,0],[0,0,0],[0,0,0]],dtype=int)

    # reward value from 'x' player point of view only in terminal states (-1: lose, 0: draw, 1: win)
    def __reward(self, Board):
        R = 0
        if (np.max(np.sum(Board,0)) == 6) | (np.max(np.sum(Board,1)) == 6) | \
            (Board[0,0] + Board[1,1] + Board[2,2] == 6) | (Board[0,2] + Board[1,1] + Board[2,0] == 6):
            R = -1
        if (R == 0):
            B = Board % 2
            if (np.max(np.sum(B,0)) == 3) | (np.max(np.sum(B,1)) == 3) | \
            (B[0,0] + B[1,1] + B[2,2] == 3) | (B[0,2] + B[1,1] + B[2,0] == 3):
                R = 1
        return R

    def end_of_game(self, _R = 0, _number_of_moves = 0, _Board = [], _action_nr = 0):
        if (np.abs(_R) > 0)|(_number_of_moves >= 9):
            return True
        else: return False

    # output: player, list of states after possible moves, rewards for moves
    def actions(self, State, player = 0):
        actions = []

        Board = State
        empty_cells = np.where(Board == 0)
        empty_cells_number = len(empty_cells[0])
                        
        for i in range(empty_cells_number):
            row = empty_cells[0][i]
            column = empty_cells[1][i]
            actions.append([row, column])

        return actions

    def next_state_and_reward(self, player, State, action):
        row, col = action
        NextState = np.copy(State)
        NextState[row, col] = player
        reward = self.__reward(NextState)
        return NextState, reward
    
    def state_key(self, State):
        return str(State)
        
    # printing to text file info about test results and particular games (each game in a row)    
    def print_test_to_file(self, filename,num_win_x, num_win_o, num_draws, Games, Rewards):
        f = open(filename,"w")
        number_of_games = len(Games)

        for g in range(number_of_games):
            Boards, Actions = Games[g]
            num_rows, num_col = np.shape(Boards[0])
            num_of_boards = len(Boards)
            result = " draw"
            if Rewards[g] == 1:
                result = " x win"
            elif Rewards[g] == -1:
                result = " o win"
            f.write("game " + str(g) + result + ":\n")
            for r in range(num_rows):
                row = ""
                for b in range(num_of_boards):
                    A = Boards[b]
                    for c in range(num_col):
                        if A[r,c] == 0:
                            row += "_"
                        elif A[r,c] == 1:
                            row += "x"
                        elif A[r,c] == 2:
                            row += "o"
                    row += "  "
                f.write(row + "\n")
            f.write("\n") 

        print("results after %d games: " % (number_of_games))
        print("x win = %d, o win = %d, draws = %d" % (num_win_x, num_win_o, num_draws))
        f.write("results after %d games: " % (number_of_games))
        f.write("x win = %d, o win = %d, draws = %d" % (num_win_x, num_win_o, num_draws))
        f.close()
    
    def move_verification(self,State,actions,NextState,player,f):
        pass

    # end of class Tictactoe

# general cross and circles game: board with given size + number of stones in a row
# as w win/loss condition
# (vertical, horizontal, diagonally) + information if new stones need to be adjecent
# to existing ones (if adjacent - also first move in the center of a board to simplify training of
# an approximator)
class Tictac_general:
    
    def __init__(self, num_of_rows, num_of_columns, num_of_stones, if_adjacent):
        self.num_of_rows = num_of_rows
        self.num_of_columns = num_of_columns
        self.num_of_stones = num_of_stones
        self.if_adjacent = if_adjacent
        self.initial_board_name = 'Tictac_general_'+str(num_of_rows)+'x'+str(num_of_columns)+'_stones'+\
            str(num_of_stones)+'_adjacent'+str(if_adjacent)

    def initial_state(self):
        return np.zeros([self.num_of_rows,self.num_of_columns],dtype=int)

    # quicker version of reward which takes into account only
    # pieses in a vertical, horizontel and diagonal / \ sequences
    # contained piece after current move 
    def __reward_after_move(self, A, row, column, player):
        R = 0
        # horizontal direction:
        i = 0
        while True:
            if column + i + 1 < self.num_of_columns:
                if A[row,column + i + 1] == player:
                    i += 1
                else: break
            else: break
        num_of_pieces = i + 1 
        i = 0
        while True:
            if column - i - 1 >= 0:
                if A[row,column - i - 1] == player:
                    i += 1
                else: break
            else: break
        num_of_pieces += i
        if num_of_pieces >= self.num_of_stones:
            R = (player == 1) - (player == 2)

        if R == 0:
            # vertical direction:
            i = 0
            while True:
                if row + i + 1 < self.num_of_rows:
                    if A[row + i + 1,column] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces = i + 1 
            i = 0
            while True:
                if row - i - 1 >= 0:
                    if A[row - i - 1,column] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces += i
            if num_of_pieces >= self.num_of_stones:
                R = (player == 1) - (player == 2)

        if R == 0:
            # diagonal \ direction:
            i = 0
            while True:
                if (row + i + 1 < self.num_of_rows)&(column + i + 1 < self.num_of_columns):
                    if A[row + i + 1,column + i + 1] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces = i + 1 
            i = 0
            while True:
                if (row - i - 1 >= 0)&(column - i - 1 >= 0):
                    if A[row - i - 1,column - i - 1] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces += i
            if num_of_pieces >= self.num_of_stones:
                R = (player == 1) - (player == 2)

        if R == 0:
            # diagonal / direction:
            i = 0
            while True:
                if (row + i + 1 < self.num_of_rows)&(column - i - 1 >= 0):
                    if A[row + i + 1,column - i - 1] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces = i + 1 
            i = 0
            while True:
                if (row - i - 1 >= 0)&(column + i + 1 < self.num_of_columns):
                    if A[row - i - 1,column + i + 1] == player:
                        i += 1
                    else: break
                else: break
            num_of_pieces += i
            if num_of_pieces >= self.num_of_stones:
                R = (player == 1) - (player == 2)
        return R
    
    
    # checking if end of game (draw)
    def end_of_game(self, _R = 0, _number_of_moves = 0, _Board = [], _action_nr = 0):
        if (np.abs(_R) > 0)|(_number_of_moves >= self.num_of_rows*self.num_of_columns):
            return True
        else: return False


    # output: player, list of states after possible moves, rewards for moves
    def actions(self, A, player = 0):
        actions = []

        empty_cells = np.where(A == 0)
        empty_cells_number = len(empty_cells[0])
        number_of_pieces = self.num_of_rows*self.num_of_columns - empty_cells_number

        if self.if_adjacent:
            if (self.if_adjacent)&(number_of_pieces == 0):
                actions.append([self.num_of_rows//2, self.num_of_columns//2])
            elif (self.if_adjacent)&(number_of_pieces == 1):
                actions.append([self.num_of_rows//2-1, self.num_of_columns//2])
                actions.append([self.num_of_rows//2-1, self.num_of_columns//2-1])
            else:
                for i in range(empty_cells_number):
                    row = empty_cells[0][i]
                    column = empty_cells[1][i]
                    if self.if_adjacent:
                        num_of_neibours = 0
                        for r in range(3):
                            for c in range(3):
                                rr = row + r - 1
                                cc = column + c - 1
                                if (rr >= 0)&(rr < self.num_of_rows)&(cc >= 0)&(cc < self.num_of_columns):
                                    num_of_neibours += (A[rr,cc] != 0)
                    if empty_cells_number == self.num_of_rows*self.num_of_columns:
                        num_of_neibours = 1
                    if (self.if_adjacent == False)|(num_of_neibours > 0):
                        actions.append([row, column])
        else:
            for i in range(empty_cells_number):
                row = empty_cells[0][i]
                column = empty_cells[1][i]
                actions.append([row, column])


        return actions
        
    def next_state_and_reward(self, player, State, action):
        row, col = action
        NextState = np.copy(State)
        NextState[row, col] = player
        reward = self.__reward_after_move(NextState, row, col, player)
        return NextState, reward
    
    def state_key(self, State):
        return str(State)

    # printing to text file info about test results and particular games (each game in a row)    
    def print_test_to_file(self, filename,num_win_x, num_win_o, num_draws, Games, Rewards):
        f = open(filename,"w")
        number_of_games = len(Games)

        for g in range(number_of_games):
            Boards, Actions = Games[g]
            num_rows, num_col = np.shape(Boards[0])
            num_of_boards = len(Boards)
            result = " draw"
            if Rewards[g] == 1:
                result = " x win"
            elif Rewards[g] == -1:
                result = " o win"
            f.write("game " + str(g) + result + ":\n")
            for r in range(num_rows):
                row = ""
                for b in range(num_of_boards):
                    A = Boards[b]
                    for c in range(num_col):
                        if A[r,c] == 0:
                            row += "_"
                        elif A[r,c] == 1:
                            row += "x"
                        elif A[r,c] == 2:
                            row += "o"
                    row += "  "
                f.write(row + "\n")
            f.write("\n") 

        print("results after %d games: " % (number_of_games))
        print("x win = %d, o win = %d, draws = %d" % (num_win_x, num_win_o, num_draws))
        f.write("results after %d games: " % (number_of_games))
        f.write("x win = %d, o win = %d, draws = %d" % (num_win_x, num_win_o, num_draws))
        f.close()

    def move_verification(self,State,actions,NextState,player,f):
        pass

    # heuristic change of Q value for given action in given state A. 
    # Calculated in local area of action (new stone placement)
    def heuristic_value_change(self, State, action, player):
        aggr_result = 0
        
        # calculation value of placing stone by __player in free cell for single line:
        # only positive return
        def result_in_line(Line,move_index,__player):
            result = 0
            num_to_down = min(self.num_of_stones-1,move_index)      # how many fields should be checked to the left
            num_to_up = min(self.num_of_stones-1,len(Line)-move_index-1)
            num_of_player_stones_full_seq = 1
            ind_zeros_down = []
            ind_zeros_up = []
            ind_last_down = move_index - num_to_down
            ind_last_up = move_index + num_to_up
            for i in range(num_to_down):
                if (Line[move_index - i - 1] == __player)&(len(ind_zeros_down) == 0):
                    num_of_player_stones_full_seq += 1
                elif Line[move_index - i - 1] == 0:
                    ind_zeros_down.append(move_index - i - 1)
                elif Line[move_index - i - 1] == 3-__player:
                    ind_last_down = move_index - i
                    break
            for i in range(num_to_up):
                if (Line[move_index + i + 1] == __player)&(len(ind_zeros_up) == 0):
                    num_of_player_stones_full_seq += 1
                elif Line[move_index + i + 1] == 0:
                    ind_zeros_up.append(move_index + i + 1)
                elif Line[move_index + i + 1] == 3-__player:
                    ind_last_up = move_index + i
                    break
            
            num_of_empty_sides = (len(ind_zeros_down) > 0) + (len(ind_zeros_up) > 0)
            if num_of_player_stones_full_seq >= self.num_of_stones:
                result = 1
            elif ind_last_up - ind_last_down + 1 < self.num_of_stones:
                #print("ind_last_down = "+str(ind_last_down)+ " ind_last_up = "+str(ind_last_up))
                result = 0
            elif num_of_empty_sides > 0:
                result_down = 0
                result_up = 0
                num_of_stones = num_of_player_stones_full_seq
                if len(ind_zeros_down) > 0:
                    result_down = 1/(5**(self.num_of_stones - num_of_player_stones_full_seq))/2
                    
                    #for i in range(ind_zeros_down[0]-ind_last_down):
                    for i in range(len(ind_zeros_down)-1):
                        num_of_stones = num_of_player_stones_full_seq + ind_zeros_down[0] - ind_zeros_down[i+1] - (i+1)
                        result_down = max(result_down, 1/(5**max(0,self.num_of_stones - num_of_stones))/(2+2**(i+1)))
                    num_of_stones += ind_zeros_down[-1] - ind_last_down
                    result_down = max(result_down, 1/(5**max(0,self.num_of_stones - num_of_stones))/(2+2**len(ind_zeros_down)))

                if len(ind_zeros_up) > 0:
                    result_up = 1/(5**(self.num_of_stones - num_of_player_stones_full_seq))/2
                    for i in range(len(ind_zeros_up)-1):
                        num_of_stones = num_of_player_stones_full_seq + ind_zeros_up[i+1] - ind_zeros_up[0] - (i+1)
                        result_up = max(result_up, 1/(5**max(0,self.num_of_stones - num_of_stones))/(2+2**(i+1)))
                    num_of_stones += ind_last_up - ind_zeros_up[-1]
                    result_up = max(result_up, 1/(5**max(0,self.num_of_stones - num_of_stones))/(2+2**len(ind_zeros_up)))
                result = result_down + result_up
                print("player "+ str(__player)+": result_down = "+str(result_down)+" result_up = "+str(result_up))
            return result
        
        row, column = action
        num_of_rows, num_of_columns = np.shape(State)

        # horizontal direction:
        result_player_horizontal = result_in_line(State[row,:],column,player)
        result_opponent_horizontal = result_in_line(State[row,:],column,3-player)
        print("horiz line move result: for player = "+str(result_player_horizontal)+", for opponent = " + str(result_opponent_horizontal))

        # vertical direction:
        result_player_vertical = result_in_line(State[:,column],row,player)
        result_opponent_vertical = result_in_line(State[:,column],row,3-player)
        print("vert line move result: for player = "+str(result_player_vertical)+", for opponent = " + str(result_opponent_vertical))

        # \ direction:
        start_shift = min(row,column)
        end_shift = min(num_of_rows - row-1, num_of_columns-column-1)
        vector_len = start_shift + end_shift + 1
        Vect = np.zeros(vector_len,dtype=int)
        for i in range(vector_len):
            Vect[i] = State[i + row - start_shift,i + column - start_shift ]
        result_player_backslash = result_in_line(Vect,start_shift,player)
        result_opponent_backslash = result_in_line(Vect,start_shift,3-player)
        print("backslash line move result: for player = "+str(result_player_backslash)+", for opponent = " + str(result_opponent_backslash))

        # / direction:
        start_shift = min(row,num_of_columns-column-1)
        end_shift = min(num_of_rows - row-1, column)
        vector_len = start_shift + end_shift + 1
        Vect = np.zeros(vector_len,dtype=int)
        for i in range(vector_len):
            #Vect[i] = State[i + row - start_shift,-i + num_of_columns - 1 - start_shift]
            Vect[i] = State[i + row - start_shift,-i + column +  start_shift]
        result_player_slash = result_in_line(Vect,start_shift,player)
        result_opponent_slash = result_in_line(Vect,start_shift,3-player)
        print("slash line move result: for player = "+str(result_player_slash)+", for opponent = " + str(result_opponent_slash))

        aggr_result = result_player_horizontal + result_player_vertical + \
            result_player_backslash + result_player_slash + \
            (result_opponent_horizontal + result_opponent_vertical + \
             result_opponent_backslash + result_opponent_slash)
        aggr_result = min(aggr_result,1)
        if player == 2:
            aggr_result = -aggr_result

        #pdb.set_trace()
        return aggr_result

    # end of class Tictac_general

