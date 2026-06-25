
import argparse
import paramiko
import sys
import concurrent.futures
from datetime import datetime

# Fungsi ini menangani satu host saja, dipisah agar bisa dijalankan bersamaan (paralel)
def proses_satu_host(hostname, user, pwd, port, default_cmd):
    # Logika bawaan: pisahkan perintah Linux dan MikroTik
    if '203' in hostname:
        command = 'ls -l'
    else:
        command = default_cmd

    output_teks = f"=== SSH to: {hostname} | Command: {command} ===\n"

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(hostname, port=port, username=user, password=pwd, timeout=10)
        stdin, stdout, stderr = client.exec_command(command)
        
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')

        if out:
            output_teks += out
        if err:
            output_teks += f"STDERR:\n{err}\n"
            
    except Exception as exc:
        output_teks += f"Error connecting to {hostname}: {exc}\n"
    finally:
        try:
            client.close()
        except Exception:
            pass
            
    output_teks += ("-" * 50) + "\n"
    return output_teks

def run_multi_ssh_paralel(hosts, user, pwd, port=22, default_cmd='ip address print'):
    # Membuat nama file log otomatis berdasarkan waktu komputer
    waktu_sekarang = datetime.now().strftime("%Y%m%d_%H%M%S")
    nama_file_log = f"results_{waktu_sekarang}.txt"
    
    print(f"[*] Memulai koneksi paralel ke {len(hosts)} perangkat...")
    
    log_keseluruhan = ""

    # MODIFIKASI: Menjalankan eksekusi secara paralel (bersamaan) menggunakan ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(hosts)) as executor:
        # Mengirimkan tugas ke masing-masing thread
        futures = [executor.submit(proses_satu_host, h, user, pwd, port, default_cmd) for h in hosts]
        
        # Menangkap hasil saat thread selesai
        for future in concurrent.futures.as_completed(futures):
            hasil = future.result()
            print(hasil, end='') # Cetak ke layar
            log_keseluruhan += hasil # Simpan ke memori untuk log

    # MODIFIKASI: Menyimpan hasil ke file teks dengan format timestamp
    with open(nama_file_log, 'w', encoding='utf-8') as f:
        f.write(log_keseluruhan)
        
    print(f"\n[+] Eksekusi Selesai! Laporan telah disimpan otomatis ke '{nama_file_log}'")

def parse_args():
    parser = argparse.ArgumentParser(description='Multi-host SSH script (Paralel & Logging)')
    parser.add_argument('-H', '--hosts', nargs='+', default=['192.168.56.2', '192.168.56.3'], help='Daftar alamat IP host (dipisah spasi)')
    parser.add_argument('-u', '--user', default='admin', help='SSH username')
    parser.add_argument('-p', '--password', default='admin', help='SSH password')
    parser.add_argument('-P', '--port', type=int, default=22, help='SSH port')
    parser.add_argument('-c', '--command', default='ip address print', help='Default command')
    return parser.parse_args()

def main():
    args = parse_args()
    run_multi_ssh_paralel(args.hosts, args.user, args.password, port=args.port, default_cmd=args.command)

if __name__ == '__main__':
    main()
    