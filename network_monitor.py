
import time
import psutil
import pingparsing
import threading
from datetime import datetime

import csv

class NetworkMonitor:
    def __init__(self, ping_target='8.8.8.8'):
        self.ping_target = ping_target
        self.ping_parser = pingparsing.PingParsing()
        self.transmitter = pingparsing.PingTransmitter()
        self.transmitter.destination = self.ping_target
        self.transmitter.count = 1
        self.running = False
        self.thread = None

        self.ping_latency = 0
        self.upload_speed = 0
        self.download_speed = 0
        self.total_sent = 0
        self.total_received = 0

        self.ping_history = []
        self.upload_history = []
        self.download_history = []

        self.min_ping = None
        self.max_ping = None
        self.min_upload = None
        self.max_upload = None
        self.min_download = None
        self.max_download = None
        
        self.min_ping_ts = None
        self.max_ping_ts = None
        self.min_upload_ts = None
        self.max_upload_ts = None
        self.min_download_ts = None
        self.max_download_ts = None

        self.last_io_counters = psutil.net_io_counters()
        self.last_time = time.time()

    def _update_stats(self):
        while self.running:
            # Ping
            try:
                result = self.transmitter.ping()
                ping_stats = self.ping_parser.parse(result).as_dict()
                self.ping_latency = ping_stats.get('rtt_avg', 0)
            except Exception:
                self.ping_latency = 0

            self.ping_history.append(self.ping_latency)
            
            now = datetime.now().strftime('%H:%M:%S')
            if self.min_ping is None or self.ping_latency < self.min_ping:
                self.min_ping = self.ping_latency
                self.min_ping_ts = now
            if self.max_ping is None or self.ping_latency > self.max_ping:
                self.max_ping = self.ping_latency
                self.max_ping_ts = now

            # Speeds
            current_io_counters = psutil.net_io_counters()
            current_time = time.time()
            time_diff = current_time - self.last_time

            if time_diff > 0:
                sent_diff = current_io_counters.bytes_sent - self.last_io_counters.bytes_sent
                recv_diff = current_io_counters.bytes_recv - self.last_io_counters.bytes_recv
                self.upload_speed = (sent_diff / time_diff) * 8 / 1_000_000  # Mbps
                self.download_speed = (recv_diff / time_diff) * 8 / 1_000_000  # Mbps
            else:
                self.upload_speed = 0
                self.download_speed = 0

            self.upload_history.append(self.upload_speed)
            self.download_history.append(self.download_speed)

            if self.min_upload is None or self.upload_speed < self.min_upload:
                self.min_upload = self.upload_speed
                self.min_upload_ts = now
            if self.max_upload is None or self.upload_speed > self.max_upload:
                self.max_upload = self.upload_speed
                self.max_upload_ts = now

            if self.min_download is None or self.download_speed < self.min_download:
                self.min_download = self.download_speed
                self.min_download_ts = now
            if self.max_download is None or self.download_speed > self.max_download:
                self.max_download = self.download_speed
                self.max_download_ts = now

            self.total_sent = current_io_counters.bytes_sent
            self.total_received = current_io_counters.bytes_recv

            self.last_io_counters = current_io_counters
            self.last_time = current_time

            time.sleep(1)

    def get_avg_ping(self):
        if not self.ping_history:
            return 0
        return sum(self.ping_history) / len(self.ping_history)

    def get_avg_upload(self):
        if not self.upload_history:
            return 0
        return sum(self.upload_history) / len(self.upload_history)

    def get_avg_download(self):
        if not self.download_history:
            return 0
        return sum(self.download_history) / len(self.download_history)

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._update_stats)
            self.thread.daemon = True
            self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def export_to_csv(self, filename):
        with open(filename, 'w', newline='') as csvfile:
            csv_writer = csv.writer(csvfile)
            csv_writer.writerow(['Timestamp', 'Ping (ms)', 'Upload (Mbps)', 'Download (Mbps)'])
            for i in range(len(self.ping_history)):
                ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ping = self.ping_history[i]
                upload = self.upload_history[i]
                download = self.download_history[i]
                csv_writer.writerow([ts, f'{ping:.2f}', f'{upload:.2f}', f'{download:.2f}'])
