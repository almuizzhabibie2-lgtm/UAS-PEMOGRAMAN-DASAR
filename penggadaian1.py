import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, date, timedelta
import sqlite3
import math

# --- Konfigurasi dan Variabel Global ---
DB_NAME = 'pegadaian.db'
# Bunga/Biaya Simpan: Misal 0.5% per periode 15 hari
BIAYA_PER_PERIODE = 0.005 # 0.5%
PERIODE_HARI = 15

# Variabel Global untuk widget UI
root = None
notebook = None
tree_barang = None
tree_gadai = None

# Widget input/output Manajemen Barang (Barang Jaminan)
entry_id_barang = None
entry_deskripsi_barang = None
spin_nilai_taksiran = None

# Widget input/output Gadai
entry_id_gadai_barang = None
spin_nilai_pinjaman = None
spin_lama_gadai = None

# Widget input/output Penebusan (Perhitungan Bunga)
entry_id_transaksi = None
label_tgl_jatuh_tempo = None
label_tgl_aktual_tebus = None
label_periode_terpakai = None
label_total_bunga = None
label_total_bayar = None
btn_selesai_tebus = None

# Data Transaksi saat ini yang sedang dicek untuk penebusan
current_transaksi_data = {}

# --- Database dan Setup ---

def setup_database():
    """Membuat tabel Barang dan Transaksi_Gadai jika belum ada."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tabel 1: Barang (Jaminan)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Barang (
            id_barang TEXT PRIMARY KEY,
            deskripsi TEXT NOT NULL,
            nilai_taksiran INTEGER NOT NULL
        )
    """)

    # Tabel 2: Transaksi_Gadai (Pinjaman)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Transaksi_Gadai (
            id_transaksi INTEGER PRIMARY KEY AUTOINCREMENT,
            id_barang TEXT NOT NULL,
            nilai_pinjaman INTEGER NOT NULL,
            tgl_gadai DATE NOT NULL,
            tgl_jatuh_tempo DATE NOT NULL,
            tgl_tebus_aktual DATE,
            status TEXT NOT NULL, -- 'Aktif' atau 'Lunas'
            FOREIGN KEY (id_barang) REFERENCES Barang(id_barang)
        )
    """)
    conn.commit()
    conn.close()

def clear_input_barang():
    """Membersihkan semua field input barang."""
    global entry_id_barang, entry_deskripsi_barang, spin_nilai_taksiran
    entry_id_barang.config(state=tk.NORMAL)
    entry_id_barang.delete(0, 'end')
    entry_deskripsi_barang.delete(0, 'end')
    spin_nilai_taksiran.delete(0, 'end')
    spin_nilai_taksiran.insert(0, "0")

# --- Logika CRUD Barang Jaminan ---

def proses_tambah_barang():
    """Menambahkan barang jaminan baru ke database."""
    global entry_id_barang, entry_deskripsi_barang, spin_nilai_taksiran

    id_barang = entry_id_barang.get()
    deskripsi = entry_deskripsi_barang.get()
    try:
        nilai_taksiran = int(spin_nilai_taksiran.get())
    except ValueError:
        messagebox.showerror("Error", "Nilai Taksiran harus berupa angka.")
        return

    if not all([id_barang, deskripsi]):
        messagebox.showerror("Error", "ID Barang dan Deskripsi wajib diisi.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO Barang (id_barang, deskripsi, nilai_taksiran) VALUES (?, ?, ?)",
                       (id_barang, deskripsi, nilai_taksiran))
        conn.commit()
        messagebox.showinfo("Sukses", f"Barang '{deskripsi}' berhasil ditambahkan.")
        clear_input_barang()
        load_data_barang()
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "ID Barang sudah ada, gunakan ID lain.")
    except Exception as e:
        messagebox.showerror("Error", str(e))
    finally:
        conn.close()

def proses_ubah_barang():
    """Mengubah detail barang jaminan yang sudah ada."""
    global entry_id_barang, entry_deskripsi_barang, spin_nilai_taksiran

    id_barang = entry_id_barang.get()
    deskripsi = entry_deskripsi_barang.get()
    try:
        nilai_taksiran = int(spin_nilai_taksiran.get())
    except ValueError:
        messagebox.showerror("Error", "Nilai Taksiran harus berupa angka.")
        return

    if not id_barang:
        messagebox.showerror("Error", "Pilih barang yang akan diubah dari tabel.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Barang SET deskripsi=?, nilai_taksiran=? WHERE id_barang=?",
                       (deskripsi, nilai_taksiran, id_barang))
        
        if cursor.rowcount == 0:
            messagebox.showwarning("Peringatan", "Barang dengan ID tersebut tidak ditemukan.")
        else:
            conn.commit()
            messagebox.showinfo("Sukses", f"Barang ID {id_barang} berhasil diubah.")
            clear_input_barang()
            load_data_barang()
            
    except Exception as e:
        messagebox.showerror("Error", str(e))
    finally:
        conn.close()

def proses_hapus_barang():
    """Menghapus barang jaminan dari database."""
    global entry_id_barang
    id_barang = entry_id_barang.get()

    if not id_barang:
        messagebox.showerror("Error", "Pilih barang yang akan dihapus dari tabel.")
        return
    
    if not messagebox.askyesno("Konfirmasi Hapus", f"Yakin ingin menghapus barang ID {id_barang}?"):
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        # Cek apakah barang sedang dijadikan jaminan (status 'Aktif')
        cursor.execute("SELECT COUNT(*) FROM Transaksi_Gadai WHERE id_barang = ? AND status = 'Aktif'", (id_barang,))
        if cursor.fetchone()[0] > 0:
            messagebox.showerror("Error", "Barang tidak bisa dihapus karena masih dijadikan jaminan pada transaksi aktif!")
            return
            
        cursor.execute("DELETE FROM Barang WHERE id_barang = ?", (id_barang,))
        
        if cursor.rowcount == 0:
            messagebox.showwarning("Peringatan", "Barang dengan ID tersebut tidak ditemukan.")
        else:
            conn.commit()
            messagebox.showinfo("Sukses", f"Barang ID {id_barang} berhasil dihapus.")
            clear_input_barang()
            load_data_barang()
            
    except Exception as e:
        messagebox.showerror("Error", str(e))
    finally:
        conn.close()

def select_barang_item(event):
    """Mengisi field input barang saat item di Treeview dipilih."""
    global tree_barang, entry_id_barang, entry_deskripsi_barang, spin_nilai_taksiran
    
    selected_item = tree_barang.focus()
    if not selected_item:
        return
        
    values = tree_barang.item(selected_item, 'values')
    if values:
        id_barang = values[0]
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id_barang, deskripsi, nilai_taksiran FROM Barang WHERE id_barang = ?", (id_barang,))
        full_data = cursor.fetchone()
        conn.close()

        if full_data:
            id_barang, deskripsi, nilai_taksiran = full_data

            clear_input_barang()
            entry_id_barang.insert(0, id_barang)
            entry_deskripsi_barang.insert(0, deskripsi)
            spin_nilai_taksiran.delete(0, 'end')
            spin_nilai_taksiran.insert(0, nilai_taksiran)
            
            # Kunci field ID Barang saat Edit
            entry_id_barang.config(state=tk.DISABLED)

# --- Logika Bunga/Penebusan ---

def hitung_biaya(nilai_pinjaman, tgl_gadai_str, tgl_aktual_str):
    """Menghitung total Bunga/Biaya Simpan."""
    global BIAYA_PER_PERIODE, PERIODE_HARI
    
    # Konversi string tanggal (YYYY-MM-DD) ke objek date
    tgl_gadai = datetime.strptime(tgl_gadai_str, '%Y-%m-%d').date()
    tgl_aktual = datetime.strptime(tgl_aktual_str, '%Y-%m-%d').date()
    
    selisih_hari = (tgl_aktual - tgl_gadai).days
    
    # Hitung jumlah periode (dibulatkan ke atas: 1 hari = 1 periode)
    # math.ceil(hari / 15)
    jumlah_periode = math.ceil(selisih_hari / PERIODE_HARI)

    # Bunga = Nilai Pinjaman * Bunga per Periode * Jumlah Periode
    total_bunga = nilai_pinjaman * BIAYA_PER_PERIODE * jumlah_periode
    
    # Pembulatan ke atas untuk kemudahan transaksi (misal, ke ratusan terdekat)
    total_bunga = math.ceil(total_bunga / 100) * 100

    return selisih_hari, jumlah_periode, total_bunga

# --- Fungsi Pemuatan Data UI ---

def load_data_barang():
    """Memuat dan menampilkan data barang ke Treeview."""
    global tree_barang
    for item in tree_barang.get_children():
        tree_barang.delete(item)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id_barang, deskripsi, nilai_taksiran FROM Barang")
    for row in cursor.fetchall():
        # Format nilai taksiran dengan pemisah ribuan
        nilai_str = f"Rp {row[2]:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
        tree_barang.insert('', 'end', values=(row[0], row[1], nilai_str))
    conn.close()

def load_data_transaksi_aktif():
    """Memuat dan menampilkan data transaksi gadai aktif ke Treeview."""
    global tree_gadai
    for item in tree_gadai.get_children():
        tree_gadai.delete(item)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id_transaksi, id_barang, nilai_pinjaman, tgl_gadai, tgl_jatuh_tempo FROM Transaksi_Gadai WHERE status = 'Aktif'")
    for row in cursor.fetchall():
        # Format nilai pinjaman dan tanggal
        nilai_str = f"Rp {row[2]:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
        tgl_gadai = datetime.strptime(row[3], '%Y-%m-%d').strftime('%d-%m-%Y')
        tgl_tempo = datetime.strptime(row[4], '%Y-%m-%d').strftime('%d-%m-%Y')
        tree_gadai.insert('', 'end', values=(row[0], row[1], nilai_str, tgl_gadai, tgl_tempo))
    conn.close()

# --- Logika Transaksi Gadai (Pinjaman) ---

def proses_gadai():
    """Memproses transaksi pemberian pinjaman (Gadai)."""
    global entry_id_gadai_barang, spin_nilai_pinjaman, spin_lama_gadai

    id_barang = entry_id_gadai_barang.get()
    
    try:
        nilai_pinjaman = int(spin_nilai_pinjaman.get())
        lama_gadai = int(spin_lama_gadai.get()) # Lama gadai dalam hari
    except ValueError:
        messagebox.showerror("Error", "Nilai Pinjaman dan Lama Gadai harus angka.")
        return

    if not id_barang or nilai_pinjaman <= 0 or lama_gadai <= 0:
        messagebox.showerror("Error", "Semua field harus diisi dengan nilai yang valid.")
        return

    tgl_gadai = date.today()
    tgl_jatuh_tempo = tgl_gadai + timedelta(days=lama_gadai)
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # 1. Cek Ketersediaan dan Nilai Taksiran Barang
        cursor.execute("SELECT nilai_taksiran FROM Barang WHERE id_barang = ?", (id_barang,))
        taksiran_data = cursor.fetchone()
        
        if taksiran_data is None:
            messagebox.showerror("Error", "Barang Jaminan tidak ditemukan.")
            return

        nilai_taksiran = taksiran_data[0]

        if nilai_pinjaman > nilai_taksiran * 0.8: # Pinjaman maks 80% dari nilai taksiran
            messagebox.showerror("Error", f"Nilai pinjaman melebihi batas (Maks: 80% dari Rp {nilai_taksiran:,.0f}).")
            return
            
        # 2. Cek apakah barang sedang dipakai di transaksi aktif lain
        cursor.execute("SELECT COUNT(*) FROM Transaksi_Gadai WHERE id_barang = ? AND status = 'Aktif'", (id_barang,))
        if cursor.fetchone()[0] > 0:
            messagebox.showerror("Error", "Barang ini sedang dalam transaksi Gadai aktif.")
            return

        # 3. Masukkan ke Tabel Transaksi_Gadai
        cursor.execute("INSERT INTO Transaksi_Gadai (id_barang, nilai_pinjaman, tgl_gadai, tgl_jatuh_tempo, status) VALUES (?, ?, ?, ?, ?)",
                       (id_barang, nilai_pinjaman, tgl_gadai.strftime('%Y-%m-%d'), tgl_jatuh_tempo.strftime('%Y-%m-%d'), 'Aktif'))
        
        conn.commit()
        nilai_str = f"Rp {nilai_pinjaman:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
        messagebox.showinfo("Sukses", f"Transaksi Gadai berhasil! Pinjaman: {nilai_str}. Jatuh Tempo: {tgl_jatuh_tempo.strftime('%d-%m-%Y')}")
        entry_id_gadai_barang.delete(0, 'end')
        load_data_transaksi_aktif()
        
    except Exception as e:
        messagebox.showerror("Error Database", str(e))
        conn.rollback()
    finally:
        conn.close()

# --- Logika Penebusan (Perhitungan Bunga) ---

def reset_detail_penebusan():
    """Mengatur ulang tampilan detail penebusan."""
    global label_tgl_jatuh_tempo, label_periode_terpakai, label_total_bunga, label_total_bayar, btn_selesai_tebus
    label_tgl_jatuh_tempo.config(text="Jatuh Tempo: -")
    label_periode_terpakai.config(text="Periode Terpakai: 0")
    label_total_bunga.config(text="Biaya Simpan: Rp 0")
    label_total_bayar.config(text="TOTAL BAYAR: Rp 0")
    btn_selesai_tebus.config(state=tk.DISABLED)

def cek_penebusan():
    """Mengecek status transaksi dan menghitung biaya simpan/bunga."""
    global entry_id_transaksi, current_transaksi_data
    global label_tgl_jatuh_tempo, label_tgl_aktual_tebus, label_periode_terpakai, label_total_bunga, label_total_bayar, btn_selesai_tebus

    id_transaksi = entry_id_transaksi.get()
    if not id_transaksi.isdigit():
        messagebox.showerror("Error", "ID Transaksi harus angka dan diisi.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT id_barang, nilai_pinjaman, tgl_gadai, tgl_jatuh_tempo FROM Transaksi_Gadai WHERE id_transaksi = ? AND status = 'Aktif'", (id_transaksi,))
    data = cursor.fetchone()
    conn.close()

    current_transaksi_data.clear()
    reset_detail_penebusan()

    if data is None:
        messagebox.showerror("Error", "ID Transaksi tidak valid atau sudah lunas.")
        return

    id_barang, nilai_pinjaman, tgl_gadai_str, tgl_jatuh_tempo_str = data
    tgl_aktual = date.today()
    tgl_aktual_str = tgl_aktual.strftime('%Y-%m-%d')
    
    # --- Panggil Logika Biaya ---
    selisih_hari, jumlah_periode, total_bunga = hitung_biaya(nilai_pinjaman, tgl_gadai_str, tgl_aktual_str)
    total_bayar = nilai_pinjaman + total_bunga
    
    # Simpan data untuk proses final
    current_transaksi_data.update({
        'id_transaksi': id_transaksi,
        'id_barang': id_barang,
        'tgl_aktual': tgl_aktual_str,
        'total_bunga': total_bunga,
        'nilai_pinjaman': nilai_pinjaman
    })

    # Tampilkan hasil di GUI
    tgl_tempo_format = datetime.strptime(tgl_jatuh_tempo_str, '%Y-%m-%d').strftime('%d-%m-%Y')
    
    bunga_str = f"Rp {total_bunga:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
    bayar_str = f"Rp {total_bayar:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    label_tgl_jatuh_tempo.config(text=f"Jatuh Tempo: {tgl_tempo_format}")
    label_tgl_aktual_tebus.config(text=f"Tgl Penebusan: {tgl_aktual.strftime('%d-%m-%Y')}")
    label_periode_terpakai.config(text=f"Durasi Gadai: {selisih_hari} Hari ({jumlah_periode} Periode)")
    label_total_bunga.config(text=f"Biaya Simpan (Bunga {BIAYA_PER_PERIODE*100}%/{PERIODE_HARI} hari): {bunga_str}")
    label_total_bayar.config(text=f"TOTAL BAYAR: {bayar_str}", font=('Arial', 14, 'bold'), fg='green')
    
    btn_selesai_tebus.config(state=tk.NORMAL)
    
    if tgl_aktual.date() > datetime.strptime(tgl_jatuh_tempo_str, '%Y-%m-%d').date():
        messagebox.showwarning("Peringatan", f"Transaksi sudah melewati jatuh tempo ({tgl_tempo_format}). Bunga dihitung hingga hari ini.")

def proses_penebusan_final():
    """Menyelesaikan penebusan, update status."""
    global current_transaksi_data, entry_id_transaksi

    data = current_transaksi_data
    if not data:
        messagebox.showerror("Error", "Mohon cek transaksi gadai terlebih dahulu.")
        return

    id_transaksi = data['id_transaksi']
    tgl_aktual_str = data['tgl_aktual']
    nilai_pinjaman = data['nilai_pinjaman']
    total_bunga = data['total_bunga']
    total_bayar = nilai_pinjaman + total_bunga
    
    bayar_str = f"Rp {total_bayar:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

    if not messagebox.askyesno("Konfirmasi Penebusan", f"Total Bayar: {bayar_str}. Sudah dibayar dan barang diambil?"):
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Update status Transaksi Gadai
        cursor.execute("UPDATE Transaksi_Gadai SET tgl_tebus_aktual = ?, status = 'Lunas' WHERE id_transaksi = ?", 
                       (tgl_aktual_str, id_transaksi))
        
        conn.commit()
        messagebox.showinfo("Sukses", f"Transaksi ID {id_transaksi} LUNAS. Total dibayar: {bayar_str}")
        
        # Reset UI
        entry_id_transaksi.delete(0, 'end')
        reset_detail_penebusan()
        current_transaksi_data.clear()
        
        # Refresh data
        load_data_transaksi_aktif()
        
    except Exception as e:
        messagebox.showerror("Error Database", str(e))
        conn.rollback()
    finally:
        conn.close()

# --- Setup GUI Utama ---

def setup_manajemen_barang(parent_frame):
    """Menyiapkan tab Manajemen Barang Jaminan."""
    global tree_barang, entry_id_barang, entry_deskripsi_barang, spin_nilai_taksiran

    # --- Frame Input ---
    frame_input = tk.LabelFrame(parent_frame, text="Input Data Barang Jaminan")
    frame_input.pack(fill='x', padx=10, pady=10)
    
    tk.Label(frame_input, text="ID Barang:").grid(row=0, column=0, padx=5, pady=2, sticky='w')
    entry_id_barang = tk.Entry(frame_input, width=40)
    entry_id_barang.grid(row=0, column=1, padx=5, pady=2, sticky='w')
    
    tk.Label(frame_input, text="Deskripsi:").grid(row=1, column=0, padx=5, pady=2, sticky='w')
    entry_deskripsi_barang = tk.Entry(frame_input, width=40)
    entry_deskripsi_barang.grid(row=1, column=1, padx=5, pady=2, sticky='w')
    
    tk.Label(frame_input, text="Nilai Taksiran (Rp):").grid(row=2, column=0, padx=5, pady=2, sticky='w')
    spin_nilai_taksiran = tk.Spinbox(frame_input, from_=10000, to=99999999, width=15)
    spin_nilai_taksiran.grid(row=2, column=1, padx=5, pady=2, sticky='w')
    spin_nilai_taksiran.delete(0, 'end')
    spin_nilai_taksiran.insert(0, "100000")

    # --- Frame Tombol Aksi ---
    frame_aksi = tk.Frame(parent_frame)
    frame_aksi.pack(fill='x', padx=10, pady=5)
    
    tk.Button(frame_aksi, text="Tambah Barang", command=proses_tambah_barang).pack(side=tk.LEFT, padx=5)
    tk.Button(frame_aksi, text="Ubah Data", command=proses_ubah_barang).pack(side=tk.LEFT, padx=5)
    tk.Button(frame_aksi, text="Hapus Barang", command=proses_hapus_barang, fg='red').pack(side=tk.LEFT, padx=5)
    tk.Button(frame_aksi, text="Bersihkan Input", command=clear_input_barang).pack(side=tk.LEFT, padx=15)

    # --- Frame Tabel (Treeview) ---
    tk.Label(parent_frame, text="Daftar Barang Jaminan").pack(pady=5)
    
    tree_barang = ttk.Treeview(parent_frame, columns=('ID', 'Deskripsi', 'Taksiran'), show='headings')
    tree_barang.heading('ID', text='ID Barang', anchor=tk.CENTER)
    tree_barang.heading('Deskripsi', text='Deskripsi Barang', anchor=tk.W)
    tree_barang.heading('Taksiran', text='Nilai Taksiran', anchor=tk.CENTER)
    
    tree_barang.column('ID', width=80, anchor=tk.CENTER)
    tree_barang.column('Deskripsi', width=350, anchor=tk.W)
    tree_barang.column('Taksiran', width=150, anchor=tk.CENTER)

    tree_barang.bind('<<TreeviewSelect>>', select_barang_item)
    
    tree_barang.pack(expand=True, fill='both', padx=10, pady=5)
    
    load_data_barang()

def setup_transaksi_gadai(parent_frame):
    """Menyiapkan tab Transaksi Gadai (Pinjaman)."""
    global entry_id_gadai_barang, spin_nilai_pinjaman, spin_lama_gadai, tree_gadai
    
    frame_gadai_input = tk.Frame(parent_frame)
    frame_gadai_input.pack(fill='x', padx=10, pady=10)
    
    tk.Label(frame_gadai_input, text="ID Barang Jaminan:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
    entry_id_gadai_barang = tk.Entry(frame_gadai_input)
    entry_id_gadai_barang.grid(row=0, column=1, padx=5, pady=5, sticky='w')
    
    tk.Label(frame_gadai_input, text="Nilai Pinjaman (Rp):").grid(row=1, column=0, padx=5, pady=5, sticky='w')
    spin_nilai_pinjaman = tk.Spinbox(frame_gadai_input, from_=1000, to=99999999, width=15)
    spin_nilai_pinjaman.grid(row=1, column=1, padx=5, pady=5, sticky='w')
    spin_nilai_pinjaman.delete(0, "end")
    spin_nilai_pinjaman.insert(0, "50000")
    
    tk.Label(frame_gadai_input, text="Lama Gadai (Hari):").grid(row=2, column=0, padx=5, pady=5, sticky='w')
    spin_lama_gadai = tk.Spinbox(frame_gadai_input, from_=15, to=180, width=5, increment=15) # Kelipatan 15 hari
    spin_lama_gadai.grid(row=2, column=1, padx=5, pady=5, sticky='w')
    spin_lama_gadai.delete(0, "end")
    spin_lama_gadai.insert(0, "30") # Default 30 hari (2 periode)
    
    tk.Button(frame_gadai_input, text="Proses Gadai", command=proses_gadai).grid(row=3, column=0, columnspan=2, pady=10)
    
    tk.Label(parent_frame, text="Daftar Transaksi Gadai Aktif").pack(pady=5)
    
    tree_gadai = ttk.Treeview(parent_frame, columns=('ID Transaksi', 'ID Barang', 'Pinjaman', 'Tgl Gadai', 'Jatuh Tempo'), show='headings')
    tree_gadai.heading('ID Transaksi', text='ID Transaksi', anchor=tk.CENTER)
    tree_gadai.heading('ID Barang', text='ID Barang', anchor=tk.CENTER)
    tree_gadai.heading('Pinjaman', text='Nilai Pinjaman', anchor=tk.CENTER)
    tree_gadai.heading('Tgl Gadai', text='Tgl Gadai', anchor=tk.CENTER)
    tree_gadai.heading('Jatuh Tempo', text='Jatuh Tempo', anchor=tk.CENTER)
    
    tree_gadai.column('ID Transaksi', width=100, anchor=tk.CENTER)
    tree_gadai.column('ID Barang', width=80, anchor=tk.CENTER)
    tree_gadai.column('Pinjaman', width=120, anchor=tk.CENTER)
    tree_gadai.column('Tgl Gadai', width=120, anchor=tk.CENTER)
    tree_gadai.column('Jatuh Tempo', width=120, anchor=tk.CENTER)

    tree_gadai.pack(expand=True, fill='both', padx=10, pady=5)
    
    load_data_transaksi_aktif()

def setup_penebusan(parent_frame):
    """Menyiapkan tab Penebusan (Logika Bunga/Biaya Simpan)."""
    global entry_id_transaksi, label_tgl_jatuh_tempo, label_tgl_aktual_tebus
    global label_periode_terpakai, label_total_bunga, label_total_bayar, btn_selesai_tebus
    
    frame_tebus_input = tk.Frame(parent_frame)
    frame_tebus_input.pack(fill='x', padx=10, pady=10)
    
    tk.Label(frame_tebus_input, text="ID Transaksi Gadai:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
    entry_id_transaksi = tk.Entry(frame_tebus_input)
    entry_id_transaksi.grid(row=0, column=1, padx=5, pady=5, sticky='w')
    
    tk.Button(frame_tebus_input, text="Cek Penebusan", command=cek_penebusan).grid(row=1, column=0, columnspan=2, pady=10)
    
    # Frame untuk menampilkan detail biaya
    frame_detail = tk.LabelFrame(parent_frame, text="Detail Penebusan & Biaya Simpan")
    frame_detail.pack(fill='x', padx=10, pady=5)
    
    label_tgl_jatuh_tempo = tk.Label(frame_detail, text="Jatuh Tempo: -")
    label_tgl_jatuh_tempo.grid(row=0, column=0, padx=5, pady=2, sticky='w')
    
    label_tgl_aktual_tebus = tk.Label(frame_detail, text=f"Tgl Penebusan: {date.today().strftime('%d-%m-%Y')}")
    label_tgl_aktual_tebus.grid(row=1, column=0, padx=5, pady=2, sticky='w')
    
    label_periode_terpakai = tk.Label(frame_detail, text="Durasi Gadai: 0 Hari (0 Periode)", fg='blue')
    label_periode_terpakai.grid(row=2, column=0, padx=5, pady=2, sticky='w')
    
    label_total_bunga = tk.Label(frame_detail, text="Biaya Simpan: Rp 0", fg='red')
    label_total_bunga.grid(row=3, column=0, padx=5, pady=5, sticky='w')

    label_total_bayar = tk.Label(frame_detail, text="TOTAL BAYAR: Rp 0", font=('Arial', 14, 'bold'), fg='green')
    label_total_bayar.grid(row=4, column=0, padx=5, pady=5, sticky='w')

    btn_selesai_tebus = tk.Button(parent_frame, text="Selesaikan Penebusan & Ambil Barang", state=tk.DISABLED, command=proses_penebusan_final)
    btn_selesai_tebus.pack(pady=10)


def main():
    """Fungsi utama untuk menjalankan aplikasi."""
    global root, notebook
    
    setup_database()
    
    root = tk.Tk()
    root.title("Aplikasi Pegadaian Sederhana")
    root.geometry("800x600")
    
    # Pengaturan Notebook (Tab)
    notebook = ttk.Notebook(root)
    notebook.pack(pady=10, padx=10, expand=True, fill="both")

    # Tab 1: Manajemen Barang (Jaminan)
    frame_barang = tk.Frame(notebook)
    notebook.add(frame_barang, text="Manajemen Barang Jaminan")
    setup_manajemen_barang(frame_barang)

    # Tab 2: Transaksi Gadai (Pinjaman)
    frame_gadai = tk.Frame(notebook)
    notebook.add(frame_gadai, text="Transaksi Gadai")
    setup_transaksi_gadai(frame_gadai)

    # Tab 3: Penebusan (Logika Bunga)
    frame_tebus = tk.Frame(notebook)
    notebook.add(frame_tebus, text="Penebusan & Biaya Simpan")
    setup_penebusan(frame_tebus)
    
    root.mainloop()

if __name__ == "__main__":
    main()