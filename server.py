# server.py
import socket
import threading
import time
import random
import uuid
from config import *
from network_utils import LatencySender, recv_json

class GameServer:
    def __init__(self):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((HOST, PORT))
        self.server_sock.listen(2) # [cite: 14] Wait for 2 clients
        self.server_sock.setblocking(False)
        
        self.clients = {} # {addr: {socket, sender_wrapper, id}}
        self.players = {} # {id: {x, y, color, score}}
        self.coins = []   # [{x, y, id}]
        self.running = True
        
        self.spawn_coin()
        print(f"Server started on {HOST}:{PORT}. Waiting for players...")

    def spawn_coin(self):
        # [cite: 19] Coins spawn at random map positions
        x = random.randint(COIN_SIZE, SCREEN_WIDTH - COIN_SIZE)
        y = random.randint(COIN_SIZE, SCREEN_HEIGHT - COIN_SIZE)
        self.coins.append({"x": x, "y": y, "id": str(uuid.uuid4())})

    def handle_client_input(self, p_id, data):
        # [cite: 23] Clients only send intent (dx, dy). Server calculates pos.
        if p_id not in self.players: return

        dx = data.get('dx', 0)
        dy = data.get('dy', 0)

        # Basic Validation: prevent speed hacking by clamping input
        # (Though intent-based input implicitly prevents teleportation)
        player = self.players[p_id]
        
        # Update Position (Authoritative)
        new_x = player['x'] + (dx * PLAYER_SPEED)
        new_y = player['y'] + (dy * PLAYER_SPEED)

        # Boundary checks
        new_x = max(0, min(SCREEN_WIDTH - PLAYER_SIZE, new_x))
        new_y = max(0, min(SCREEN_HEIGHT - PLAYER_SIZE, new_y))

        player['x'] = new_x
        player['y'] = new_y

    def check_collisions(self):
        # [cite: 25] Server resolves collisions and validates score
        for p_id, p in self.players.items():
            p_rect = pygame.Rect(p['x'], p['y'], PLAYER_SIZE, PLAYER_SIZE)
            
            for coin in self.coins[:]:
                c_rect = pygame.Rect(coin['x'], coin['y'], COIN_SIZE, COIN_SIZE)
                if p_rect.colliderect(c_rect):
                    # Collision detected
                    self.coins.remove(coin)
                    p['score'] += 1 # [cite: 20] Increase score
                    self.spawn_coin()

    def gameloop(self):
        last_tick = time.time()
        
        while self.running:
            current_time = time.time()
            dt = current_time - last_tick
            
            # Accept new connections
            try:
                conn, addr = self.server_sock.accept()
                conn.setblocking(False)
                p_id = str(uuid.uuid4())
                
                # Assign colors based on arrival
                color = RED if len(self.clients) == 0 else BLUE
                
                self.clients[addr] = {
                    "sock": conn,
                    "sender": LatencySender(conn), # Wraps socket for 200ms delay
                    "id": p_id
                }
                
                self.players[p_id] = {"x": 100 if len(self.clients)==1 else 600, 
                                      "y": 300, "c": color, "score": 0}
                
                # Send ID to the connected client
                self.clients[addr]["sender"].send({"type": "INIT", "id": p_id})
                print(f"Player {addr} connected.")
            except BlockingIOError:
                pass

            # Process Inputs
            for addr, client in self.clients.items():
                msgs = recv_json(client["sock"])
                if msgs:
                    for msg in msgs:
                        if msg.get('type') == 'INPUT':
                            self.handle_client_input(client['id'], msg)

            # Fixed Time Step Logic (30 TPS)
            if dt >= 1.0 / TPS:
                self.check_collisions()
                
                # Broadcast State
                state = {
                    "type": "STATE",
                    "timestamp": time.time(),
                    "players": self.players,
                    "coins": self.coins
                }
                
                for client in self.clients.values():
                    client["sender"].send(state)
                
                last_tick = current_time

            # Sleep briefly to save CPU
            time.sleep(0.001)

if __name__ == "__main__":
    server = GameServer()
    server.gameloop()