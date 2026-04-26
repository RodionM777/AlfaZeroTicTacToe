import numpy as np
import time
import os
import math
import pickle  # Required for saving the memory vault
import board_games_fun as bfun
import board_graphical_interface as bgra

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim

# ==========================================
# 1. THE NEURAL NETWORK (Simple Convolutional)
# ==========================================
class AlphaZeroNet(nn.Module):
    def __init__(self, rows=7, cols=7, action_size=49):
        super(AlphaZeroNet, self).__init__()
        self.rows = rows
        self.cols = cols
        self.action_size = action_size
        
        # Convolutional layers to "see" the board
        self.conv1 = nn.Conv2d(1, 64, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(128, 128, kernel_size=3, padding=1)
        
        # Policy Head (Predicts best moves)
        self.pol_conv = nn.Conv2d(128, 2, kernel_size=1)
        self.pol_fc = nn.Linear(2 * rows * cols, action_size)
        
        # Value Head (Predicts who will win)
        self.val_conv = nn.Conv2d(128, 1, kernel_size=1)
        self.val_fc1 = nn.Linear(1 * rows * cols, 64)
        self.val_fc2 = nn.Linear(64, 1)

    def forward(self, x):
        # x is a tensor of shape (batch, 1, rows, cols)
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        
        # Policy output
        pol = F.relu(self.pol_conv(x))
        pol = pol.view(pol.size(0), -1) 
        pol = self.pol_fc(pol)
        pol = F.softmax(pol, dim=1) # Probability distribution
        
        # Value output
        val = F.relu(self.val_conv(x))
        val = val.view(val.size(0), -1)
        val = F.relu(self.val_fc1(val))
        val = torch.tanh(self.val_fc2(val)) # Output between -1 and 1
        
        return pol, val

# ==========================================
# 2. MONTE CARLO TREE SEARCH (MCTS)
# ==========================================
class MCTSNode:
    def __init__(self, parent=None, prior_p=0.0):
        self.parent = parent
        self.children = {}
        self.visits = 0
        self.value_sum = 0
        self.prior_p = prior_p

    @property
    def q_value(self):
        if self.visits == 0:
            return 0
        return self.value_sum / self.visits

    def expand(self, action_probs):
        for action, prob in action_probs:
            if action not in self.children:
                self.children[action] = MCTSNode(parent=self, prior_p=prob)

    def select_child(self, c_puct=2.0):
        best_score = -float('inf')
        best_action = None
        best_child = None

        for action, child in self.children.items():
            # PUCT formula
            u = c_puct * child.prior_p * math.sqrt(self.visits) / (1 + child.visits)
            
           
            
            score = -child.q_value + u 
            
            if score > best_score:
                best_score = score
                best_action = action
                best_child = child
        return best_action, best_child

    def backpropagate(self, value):
        self.visits += 1
        self.value_sum += value
        if self.parent is not None:
            # Value flips perspective for the parent
            self.parent.backpropagate(-value)

class MCTS:
    def __init__(self, game_obj, network, num_simulations=100):
        self.game_obj = game_obj
        self.network = network
        self.num_simulations = num_simulations

    def get_action_probs(self, state, player, temp=1.0):
        root = MCTSNode()
        
        for _ in range(self.num_simulations):
            node = root
            sim_state = np.copy(state)
            sim_player = player
            
            is_terminal = False
            reward = 0
            
            # 1. Select
            while len(node.children) > 0:
                action_idx, node = node.select_child()
                row = action_idx // self.game_obj.num_of_columns
                col = action_idx % self.game_obj.num_of_columns
                
                # Make the move
                sim_state, reward = self.game_obj.next_state_and_reward(sim_player, sim_state, [row, col])
                
                # Check if this move ended the game
                if self.game_obj.end_of_game(reward, np.count_nonzero(sim_state), sim_state):
                    is_terminal = True
                    sim_player = 3 - sim_player # Switch perspective for backpropagation
                    break
                    
                sim_player = 3 - sim_player

            # 2. Evaluate
            if is_terminal:
                if reward == 0:
                    value = 0.0
                else:
                    value = reward if sim_player == 1 else -reward
                node.backpropagate(value)
                continue

            # Evaluate with Neural Net
            net_input = self.prepare_state_for_net(sim_state, sim_player)
            with torch.no_grad():
                policy, value = self.network(net_input)
            
            policy = policy.squeeze().cpu().numpy()
            value = value.item()

            # 3. Expand
            actions = self.game_obj.actions(sim_state, sim_player)
            valid_actions = []
            for a in actions:
                idx = a[0] * self.game_obj.num_of_columns + a[1]
                valid_actions.append((idx, policy[idx]))
                
            # Normalize probabilities
            sum_probs = sum(p for _, p in valid_actions)
            if sum_probs > 0:
                valid_actions = [(a, p / sum_probs) for a, p in valid_actions]
            else:
                valid_actions = [(a, 1.0 / len(valid_actions)) for a, _ in valid_actions]
                
            node.expand(valid_actions)
            
            # 4. Backpropagate
            node.backpropagate(value)

        action_probs = np.zeros(self.game_obj.num_of_rows * self.game_obj.num_of_columns)
        for action, child in root.children.items():
            action_probs[action] = child.visits
            
        if temp == 0:
            best_action = np.argmax(action_probs)
            action_probs = np.zeros_like(action_probs)
            action_probs[best_action] = 1.0
        else:
            action_probs = action_probs ** (1.0 / temp)
            action_probs /= np.sum(action_probs)
            
        return action_probs

    def prepare_state_for_net(self, state, player):
        net_state = np.zeros_like(state, dtype=np.float32)
        net_state[state == player] = 1.0
        net_state[state == (3 - player)] = -1.0
        return torch.FloatTensor(net_state).unsqueeze(0).unsqueeze(0)

# ==========================================
# 3. STRATEGY WRAPPER (To work with GUI)
# ==========================================
class Strategy_AlphaZero:
    def __init__(self, game_obj, network, num_simulations=100):
        self.game_obj = game_obj
        self.mcts = MCTS(game_obj, network, num_simulations)
    
    def choose_action(self, state, player):
        # Temp=0.1 means play competitively
        probs = self.mcts.get_action_probs(state, player, temp=0.1)
        action_idx = np.argmax(probs)
        row = action_idx // self.game_obj.num_of_columns
        col = action_idx % self.game_obj.num_of_columns
        
        actions = self.game_obj.actions(state, player)
        for i, act in enumerate(actions):
            if act == [row, col]:
                return i, 0 
        return None, 0

# ==========================================
# 4. TRAINING LOOP (With Memory Vault)
# ==========================================
def train_alphazero(game_obj, episodes=50, mcts_simulations=50, epochs=5, existing_net=None):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training on {device}...")

    # Use the loaded brain if it exists, otherwise create a new one
    if existing_net is not None:
        net = existing_net
    else:
        net = AlphaZeroNet(game_obj.num_of_rows, game_obj.num_of_columns).to(device)
        
    optimizer = optim.Adam(net.parameters(), lr=0.002)
    
    # 1. THE GLOBAL MEMORY VAULT (Load from file!)
    memory_path = "alphazero_7x7_memory.pkl"
    if os.path.exists(memory_path):
        with open(memory_path, 'rb') as f:
            memory = pickle.load(f)
        print(f"Loaded {len(memory)} past moves from memory vault!")
    else:
        memory = []
    
    for episode in range(episodes):
        print(f"Episode {episode+1}/{episodes}")
        net.eval()
        
        mcts = MCTS(game_obj, net, mcts_simulations)
        examples = [] 
        
        state = game_obj.initial_state()
        player = 1
        step = 0
        
        # Self-Play
        while True:
            step += 1
            temp = 1.0 if step < 15 else 0.1 
            
            action_probs = mcts.get_action_probs(state, player, temp)
            net_state = mcts.prepare_state_for_net(state, player).squeeze(0)
            examples.append((net_state, action_probs, player))
            
            action_idx = np.random.choice(len(action_probs), p=action_probs)
            row = action_idx // game_obj.num_of_columns
            col = action_idx % game_obj.num_of_columns
            
            state, reward = game_obj.next_state_and_reward(player, state, [row, col])
            
            if game_obj.end_of_game(reward, step, state):
                for ex_state, ex_probs, ex_player in examples:
                    val = 0
                    if reward != 0:
                        val = 1.0 if ex_player == player else -1.0
                    # Add all moves from this game to the GLOBAL memory
                    memory.append((ex_state, ex_probs, val))
                break
            
            player = 3 - player
            
    # 2. SAVE THE MEMORY VAULT
    with open(memory_path, 'wb') as f:
        # Save only the last 20,000 moves so your computer's RAM doesn't explode
        pickle.dump(memory[-20000:], f)

    # 3. TRAINING ON THE MEMORY VAULT
    print(f"Collected {len(memory)} total moves. Starting batch training...")
    net.train()
    batch_size = 64 # Study memories in chunks
    
    for epoch in range(epochs):
        # Shuffle memories so the AI learns generalized rules, not specific game orders
        np.random.shuffle(memory)
        
        for i in range(0, len(memory), batch_size):
            mini_batch = memory[i:i+batch_size]
            
            batch_states = torch.stack([ex[0] for ex in mini_batch]).to(device)
            batch_probs = torch.FloatTensor(np.array([ex[1] for ex in mini_batch])).to(device)
            batch_vals = torch.FloatTensor(np.array([[ex[2]] for ex in mini_batch])).to(device)

            optimizer.zero_grad()
            out_pol, out_val = net(batch_states)
            
            loss_val = F.mse_loss(out_val, batch_vals) 
            loss_pol = -torch.sum(batch_probs * torch.log(out_pol + 1e-8)) / batch_states.size(0) 
            
            loss = loss_val + loss_pol
            loss.backward()
            optimizer.step()
                
    print("Training phase finished!")
    return net

# ==========================================
# 5. MAIN EXECUTION
# ==========================================
def experiment_par_train():
    # 7x7 board, 4 to win, not adjacent
    game = bfun.Tictac_general(7, 7, 4, False)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    net = AlphaZeroNet(game.num_of_rows, game.num_of_columns).to(device)
    
    # Save file explicitly named for the simple network
    model_path = "alphazero_7x7_simple_model.pth"
    
    # 1. LOAD PREVIOUS BRAIN (if it exists)
    if os.path.exists(model_path):
        print(f"Loading previously trained AI brain from {model_path}...")
        net.load_state_dict(torch.load(model_path, map_location=device))
    else:
        print("No saved brain found. Starting from scratch...")

    # --- TRAINING TOGGLE ---
    TRAIN_MODE = True  # Set to False if you just want to play, True to train
    
    if TRAIN_MODE:
        print("Starting heavy training...")
        # Train with 50 games at a time. It will remember past games and use the loaded brain!
        net = train_alphazero(game, episodes=300, mcts_simulations=800, epochs=100, existing_net=net)
        
        torch.save(net.state_dict(), model_path)
        print(f"Brain saved to {model_path}!")

    # 2. PLAYING GAME
    # MCTS_simulations = 400 means the AI will think 400 moves ahead against YOU
    ai_strategy = Strategy_AlphaZero(game, net, num_simulations=400)
    
    print("Launching GUI...")
    gui = bgra.Interface_Tictac_general(game)
    gui.play_with_strategy(game_object=game, strategy=ai_strategy, str_player=2)

if __name__ == "__main__":
    experiment_par_train()