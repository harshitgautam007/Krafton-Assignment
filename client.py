# client.py
import pygame
import socket
import json
import time
from config import *
from network_utils import LatencySender, recv_json

class GameClient:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Krafton Test - Client")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 18)

        # Networking
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((HOST, PORT))
        self.sock.setblocking(False)
        self.sender = LatencySender(self.sock)
        
        self.my_id = None
        self.running = True
        
        self.state_buffer = [] 
        self.local_coins = []
        self.local_players = {}

    def handle_network(self):
        msgs = recv_json(self.sock)
        if not msgs: return

        for msg in msgs:
            if msg['type'] == 'INIT':
                self.my_id = msg['id']
                print(f"Assigned ID: {self.my_id}")
            
            elif msg['type'] == 'STATE':
                self.state_buffer.append(msg)
                # Sort by timestamp to ensure order despite network jitter
                self.state_buffer.sort(key=lambda x: x['timestamp'])
                # Keep buffer manageable
                if len(self.state_buffer) > TPS * 2:
                    self.state_buffer.pop(0)

    def interpolate_entities(self):
        """
        Calculates render position based on past server states.
        Target Time = Current Time - 300ms (INTERPOLATION_OFFSET)
        """
        render_time = time.time() - INTERPOLATION_OFFSET
        
        if len(self.state_buffer) < 2:
            return # Not enough data yet, keep showing last frame

        # Drop extremely old packets (older than 1 second) to prevent memory leaks
        while len(self.state_buffer) > 2 and self.state_buffer[1]['timestamp'] < render_time:
            self.state_buffer.pop(0)

        # Find the two states surrounding render_time
        prev_state = self.state_buffer[0]
        next_state = None
        
        for state in self.state_buffer:
            if state['timestamp'] >= render_time:
                next_state = state
                break
        
        if not next_state:
            # We are waiting for data (Lag spike > 300ms), don't update positions
            return 

        prev_state = self.state_buffer[max(0, self.state_buffer.index(next_state) - 1)]

        # Calculate Interpolation Alpha
        time_diff = next_state['timestamp'] - prev_state['timestamp']
        if time_diff == 0: 
            alpha = 0
        else:
            alpha = (render_time - prev_state['timestamp']) / time_diff

        # Update Coins (Snap to position, no interpolation needed for static items)
        self.local_coins = next_state['coins']

        # Interpolate Players
        server_players_next = next_state['players']
        server_players_prev = prev_state['players']

        temp_players = {}
        for p_id, p_data_next in server_players_next.items():
            if p_id in server_players_prev:
                p_data_prev = server_players_prev[p_id]
                
                # Linear Interpolation
                lerp_x = p_data_prev['x'] + (p_data_next['x'] - p_data_prev['x']) * alpha
                lerp_y = p_data_prev['y'] + (p_data_next['y'] - p_data_prev['y']) * alpha
                
                temp_players[p_id] = {
                    "x": lerp_x,
                    "y": lerp_y,
                    "c": p_data_next['c'],
                    "score": p_data_next['score']
                }
            else:
                # New player just joined, snap to position
                temp_players[p_id] = p_data_next

        # Update the main player list only if interpolation succeeded
        self.local_players = temp_players

    def run(self):
        print("Client started. Waiting for server data...")
        while self.running:
            # 1. Input
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
            
            keys = pygame.key.get_pressed()
            dx, dy = 0, 0
            if keys[pygame.K_LEFT]: dx = -1
            if keys[pygame.K_RIGHT]: dx = 1
            if keys[pygame.K_UP]: dy = -1
            if keys[pygame.K_DOWN]: dy = 1

            if dx != 0 or dy != 0:
                self.sender.send({"type": "INPUT", "dx": dx, "dy": dy})

            # 2. Logic
            self.handle_network()
            self.interpolate_entities()

            # 3. Render
            self.screen.fill(BLACK)

            if not self.local_players and not self.local_coins:
                # Show loading text if strictly no data
                loading_text = self.font.render("Connecting...", True, WHITE)
                self.screen.blit(loading_text, (SCREEN_WIDTH//2 - 50, SCREEN_HEIGHT//2))
            else:
                for coin in self.local_coins:
                    pygame.draw.circle(self.screen, YELLOW, (int(coin['x']), int(coin['y'])), COIN_SIZE)

                for p_id, p in self.local_players.items():
                    color = tuple(p['c'])
                    rect = pygame.Rect(int(p['x']), int(p['y']), PLAYER_SIZE, PLAYER_SIZE)
                    pygame.draw.rect(self.screen, color, rect)
                    
                    score_text = self.font.render(f"{p['score']}", True, WHITE)
                    self.screen.blit(score_text, (p['x'], p['y'] - 20))

            pygame.display.flip()
            self.clock.tick(FPS)

        self.sender.close()
        pygame.quit()

if __name__ == "__main__":
    client = GameClient()
    client.run()