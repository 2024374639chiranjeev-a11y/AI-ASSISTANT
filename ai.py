import tkinter as tk
from tkinter import messagebox
from tkinter import scrolledtext
import sqlite3
import os

DB_FILE = "chat_history.db"

# ==========================================
# 1. DATABASE HELPER FUNCTIONS (SQLite)
# ==========================================

def db_init():
    """Initializes the SQLite database tables."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            sender TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()

def db_create_conversation(title):
    """Creates a new conversation and returns its ID."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO conversations (title) VALUES (?)", (title,))
    conv_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return conv_id

def db_save_message(conversation_id, sender, text):
    """Saves a message in the database."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (conversation_id, sender, text) VALUES (?, ?, ?)",
        (conversation_id, sender, text)
    )
    conn.commit()
    conn.close()

def db_get_conversations():
    """Retrieves all conversations sorted by creation date descending."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, created_at FROM conversations ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def db_get_messages(conversation_id):
    """Retrieves all messages for a specific conversation."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT sender, text FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conversation_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def db_has_conversations():
    """Checks if there are any conversations in the database."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM conversations")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


# ==========================================
# 2. CHAT APP GUI CLASS (Tkinter)
# ==========================================

class ChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Antigravity Chat Assistant")
        self.root.geometry("700x650")
        self.root.configure(bg="#1e1e24")
        
        self.current_conversation_id = None
        
        # Initialize the database
        db_init()
        
        # Setup application layout
        self.setup_ui()
        
        # Start a new conversation by default
        self.start_new_chat()

    def setup_ui(self):
        """Sets up the layout, components, and color themes."""
        # Top Header Frame
        header_frame = tk.Frame(self.root, bg="#1e1e24", height=50)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        header_frame.pack_propagate(False)
        
        header_label = tk.Label(
            header_frame, text="Antigravity Chat", 
            font=("Segoe UI", 14, "bold"), bg="#1e1e24", fg="#ffffff"
        )
        header_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        # Middle Chat Log Area
        main_frame = tk.Frame(self.root, bg="#1e1e24")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Scrollable Chat Text Display
        self.chat_area = scrolledtext.ScrolledText(
            main_frame, bg="#151518", fg="#ececf1", 
            insertbackground="white", font=("Segoe UI", 11), 
            padx=15, pady=15, bd=0, highlightthickness=0,
            wrap=tk.WORD
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for beautiful and readable formatting
        self.chat_area.tag_config("tag_user_header", foreground="#68b0ff", font=("Segoe UI", 11, "bold"))
        self.chat_area.tag_config("tag_user_body", foreground="#ececf1", font=("Segoe UI", 11))
        
        self.chat_area.tag_config("tag_ai_header", foreground="#7bf1a8", font=("Segoe UI", 11, "bold"))
        self.chat_area.tag_config("tag_ai_body", foreground="#ececf1", font=("Segoe UI", 11))
        
        self.chat_area.tag_config("tag_system_header", foreground="#ffb3ba", font=("Segoe UI", 10, "italic"))
        self.chat_area.tag_config("tag_system_body", foreground="#b0b0b0", font=("Segoe UI", 10, "italic"))
        
        # Bottom Input Area Frame
        input_container = tk.Frame(self.root, bg="#1e1e24", height=100)
        input_container.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(0, 20))
        input_container.pack_propagate(False)
        
        # Entry field for typing messages
        self.entry_field = tk.Entry(
            input_container, bg="#2b2b36", fg="#ffffff", 
            insertbackground="white", font=("Segoe UI", 11),
            bd=0, highlightthickness=1, highlightbackground="#3a3a4a", highlightcolor="#10A37F"
        )
        self.entry_field.pack(fill=tk.BOTH, expand=True, side=tk.TOP, pady=(0, 10))
        self.entry_field.focus_set()
        
        # Bind the Enter key to send message
        self.entry_field.bind("<Return>", self.send_message)
        
        # Toolbar Frame for Buttons
        toolbar = tk.Frame(input_container, bg="#1e1e24")
        toolbar.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Send Button
        self.send_btn = tk.Button(
            toolbar, text="Send", font=("Segoe UI", 10, "bold"),
            bg="#10A37F", fg="white", activebackground="#0e8c6d", activeforeground="white",
            bd=0, relief="flat", padx=20, pady=6, command=self.send_message
        )
        self.send_btn.pack(side=tk.RIGHT)
        
        # New Chat Button
        self.new_chat_btn = tk.Button(
            toolbar, text="+ New Chat", font=("Segoe UI", 10),
            bg="#3a3a4a", fg="white", activebackground="#4f4f64", activeforeground="white",
            bd=0, relief="flat", padx=15, pady=6, command=self.start_new_chat
        )
        self.new_chat_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # History Button
        self.history_btn = tk.Button(
            toolbar, text="History", font=("Segoe UI", 10),
            bg="#3a3a4a", fg="white", activebackground="#4f4f64", activeforeground="white",
            bd=0, relief="flat", padx=15, pady=6, command=self.open_history_window
        )
        self.history_btn.pack(side=tk.LEFT)
        
        # Hover animations for buttons
        self.bind_button_hover(self.send_btn, "#10A37F", "#15b890")
        self.bind_button_hover(self.new_chat_btn, "#3a3a4a", "#4a4a5e")
        self.bind_button_hover(self.history_btn, "#3a3a4a", "#4a4a5e")

    def bind_button_hover(self, button, normal_color, hover_color):
        """Creates dynamic hover animations for UI buttons."""
        button.bind("<Enter>", lambda e: button.config(bg=hover_color))
        button.bind("<Leave>", lambda e: button.config(bg=normal_color))

    def append_message(self, sender, text):
        """Appends a message to the chat display with specific formatting."""
        self.chat_area.config(state="normal")
        
        # Add extra separation space if not empty
        if self.chat_area.get("1.0", tk.END).strip() != "":
            self.chat_area.insert(tk.END, "\n\n")
            
        tag = sender.lower()
        
        # Append Header (Sender Name)
        self.chat_area.insert(tk.END, f"{sender}\n", f"tag_{tag}_header")
        # Append Message Body
        self.chat_area.insert(tk.END, text, f"tag_{tag}_body")
        
        self.chat_area.config(state="disabled")
        self.chat_area.see(tk.END)

    def start_new_chat(self):
        """Clears the chat area and resets conversation state."""
        self.current_conversation_id = None
        self.chat_area.config(state="normal")
        self.chat_area.delete("1.0", tk.END)
        self.chat_area.config(state="disabled")
        
        self.append_message("System", "Started a new conversation session. Type a message and press Enter or Send!")

    def send_message(self, event=None):
        """Sends the user's input, saves it to SQLite, and triggers the AI response."""
        message = self.entry_field.get().strip()
        if not message:
            return
            
        # Clear input field
        self.entry_field.delete(0, tk.END)
        
        # If starting a new session, create a conversation entry in DB
        if self.current_conversation_id is None:
            # Title is first 30 chars of the message
            title = message[:30] + ("..." if len(message) > 30 else "")
            self.current_conversation_id = db_create_conversation(title)
            
        # Save user message to database
        db_save_message(self.current_conversation_id, "User", message)
        
        # Display user message
        self.append_message("User", message)
        
        # Disable entry temporarily to simulate processing
        self.entry_field.config(state="disabled")
        self.send_btn.config(state="disabled")
        
        # Simulate AI responding after a brief mock delay
        self.root.after(600, lambda: self.ai_respond(message))

    def ai_respond(self, user_message):
        """Generates a mock AI response and saves it to the database."""
        # Enable input entry back
        self.entry_field.config(state="normal")
        self.send_btn.config(state="normal")
        self.entry_field.focus_set()
        
        # Create a friendly mock response
        ai_response = f"I received your message: \"{user_message}\". This is a local mock response running from the SQLite database test application. Type another message to keep chatting!"
        
        # Save AI response to database
        db_save_message(self.current_conversation_id, "AI", ai_response)
        
        # Display AI response
        self.append_message("AI", ai_response)

    def open_history_window(self):
        """Displays historical conversations or informs the user if none exist."""
        # Task Constraint: Handle the case where the database is empty — show 'No history yet'
        if not db_has_conversations():
            messagebox.showinfo("History", "No history yet")
            return
            
        # Create a Top-Level Pop-up window for displaying past conversations
        history_win = tk.Toplevel(self.root)
        history_win.title("Conversation History")
        history_win.geometry("450x400")
        history_win.configure(bg="#1e1e24")
        history_win.transient(self.root)  # Keep window on top of parent
        history_win.grab_set()           # Focus input context on this window
        
        # Title Header
        title_lbl = tk.Label(
            history_win, text="Select a Past Conversation", 
            font=("Segoe UI", 12, "bold"), bg="#1e1e24", fg="#ffffff", pady=15
        )
        title_lbl.pack(side=tk.TOP)
        
        # List Frame
        list_frame = tk.Frame(history_win, bg="#1e1e24")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Listbox styled to match the dark theme
        listbox = tk.Listbox(
            list_frame, 
            bg="#151518", fg="#ececf1", 
            selectbackground="#10A37F", selectforeground="#ffffff",
            font=("Segoe UI", 10), bd=0, highlightthickness=0,
            yscrollcommand=scrollbar.set
        )
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)
        
        # Load conversations from database
        conversations = db_get_conversations()
        
        # Map listbox items to DB conversation IDs
        index_map = {}
        for idx, (conv_id, title, created_at) in enumerate(conversations):
            # Format: "Title (YYYY-MM-DD)"
            date_part = created_at.split()[0] if created_at else ""
            listbox.insert(tk.END, f" {title} ({date_part})")
            index_map[idx] = conv_id
            
        def load_selected_conversation():
            selection = listbox.curselection()
            if not selection:
                return
            selected_idx = selection[0]
            conv_id = index_map[selected_idx]
            
            # Load selected conversation
            self.load_conversation(conv_id)
            history_win.destroy()
            
        # Button Container at the bottom
        btn_frame = tk.Frame(history_win, bg="#1e1e24", pady=15)
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Load Button
        load_btn = tk.Button(
            btn_frame, text="Load Chat", font=("Segoe UI", 10, "bold"),
            bg="#10A37F", fg="white", activebackground="#0e8c6d", activeforeground="white",
            bd=0, relief="flat", padx=20, pady=6, command=load_selected_conversation
        )
        load_btn.pack(side=tk.LEFT, padx=30)
        
        # Close Button
        close_btn = tk.Button(
            btn_frame, text="Close", font=("Segoe UI", 10),
            bg="#3a3a4a", fg="white", activebackground="#4f4f64", activeforeground="white",
            bd=0, relief="flat", padx=20, pady=6, command=history_win.destroy
        )
        close_btn.pack(side=tk.RIGHT, padx=30)
        
        # Hover styling for popup buttons
        self.bind_button_hover(load_btn, "#10A37F", "#15b890")
        self.bind_button_hover(close_btn, "#3a3a4a", "#4a4a5e")
        
        # Double-clicking on a listbox item loads that chat conversation directly
        listbox.bind("<Double-Button-1>", lambda e: load_selected_conversation())

    def load_conversation(self, conv_id):
        """Loads all historical messages of a conversation from the SQLite database."""
        self.current_conversation_id = conv_id
        
        # Clear the chat text area
        self.chat_area.config(state="normal")
        self.chat_area.delete("1.0", tk.END)
        self.chat_area.config(state="disabled")
        
        # Retrieve messages for this conversation
        messages = db_get_messages(conv_id)
        if not messages:
            self.append_message("System", "No messages in this conversation.")
            return
            
        # Append each message with correct formatting
        for sender, text in messages:
            self.append_message(sender, text)


# ==========================================
# 3. APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":
    root = tk.Tk()
    app = ChatApp(root)
    root.mainloop()
