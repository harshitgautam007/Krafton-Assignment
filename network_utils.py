# network_utils.py
import time
import json
import socket
import threading
import queue
from config import LATENCY_MS, BUF_SIZE

class LatencySender:
    """
    Wraps a socket to simulate network delay.
    Requirement: Introduce ~200ms latency to all data sent.
    """
    def __init__(self, sock):
        self.sock = sock
        self.send_queue = queue.Queue()
        self.running = True
        self.thread = threading.Thread(target=self._worker)
        self.thread.start()

    def send(self, data):
        # Package data with the time it should be sent (Now + 200ms)
        release_time = time.time() + (LATENCY_MS / 1000.0)
        self.send_queue.put((release_time, data))

    def _worker(self):
        while self.running:
            if not self.send_queue.empty():
                release_time, data = self.send_queue.queue[0]
                if time.time() >= release_time:
                    self.send_queue.get() # Remove from queue
                    try:
                        # Send JSON encoded data
                        msg = json.dumps(data) + "\n"
                        self.sock.sendall(msg.encode('utf-8'))
                    except:
                        pass
                else:
                    time.sleep(0.01) # Wait a bit to prevent busy waiting
            else:
                time.sleep(0.01)

    def close(self):
        self.running = False
        self.thread.join()

def recv_json(sock):
    """Helper to receive newline-delimited JSON"""
    try:
        data = sock.recv(BUF_SIZE).decode('utf-8')
        if not data: return None
        # Handle sticky packets (multiple JSONs in one recv)
        messages = data.strip().split('\n')
        parsed = []
        for m in messages:
            try:
                parsed.append(json.loads(m))
            except:
                pass
        return parsed
    except BlockingIOError:
        return []
    except:
        return None