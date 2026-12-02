import sys
import os
import re
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QLineEdit, QWidget,
    QVBoxLayout, QHBoxLayout, QScrollArea, QLabel
)
from PySide6.QtCore import Qt, Signal, QThread
from PyPDF2 import PdfReader

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq

from PySide6.QtGui import QIcon
from PySide6.QtGui import QPixmap  # ضروري استيراد QPixmap

# -----------------------------
# Constants
# -----------------------------
PDF_PATH = "child labor.pdf"
INDEX_DIR = "faiss_index"
GROQ_API_KEY = "YOUR_GROQ_API_KEY"

# 400 50 800 200
CHUNK_SIZE = 400
CHUNK_OVERLAP = 50
K_VALUE = 5

# -----------------------------
# Prepare vector store
# -----------------------------
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
if os.path.exists(INDEX_DIR):
    vectorstore = FAISS.load_local(INDEX_DIR, embeddings, allow_dangerous_deserialization=True)
else:
    pdf_text = ""
    for page in PdfReader(PDF_PATH).pages:
        text = page.extract_text()
        if text:
            pdf_text += text
    chunks = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP).split_text(pdf_text)
    vectorstore = FAISS.from_texts(chunks, embeddings)
    vectorstore.save_local(INDEX_DIR)
retriever = vectorstore.as_retriever(search_kwargs={"k": K_VALUE})

# -----------------------------
# Child labor classifier
# -----------------------------
def is_child_labor_question(question: str) -> bool:
    llm = ChatGroq(temperature=0, groq_api_key=GROQ_API_KEY, model_name="llama-3.1-8b-instant")
    prompt = f"""
    Decide if the following question is about child labor.
    Respond ONLY with yes or no.

    Question: {question}
    """
    result = llm.invoke(prompt)
    text = result.content.lower() if hasattr(result, "content") else str(result).lower()
    return "yes" in text

# -----------------------------
# Prompt Template
# -----------------------------
prompt_template = PromptTemplate.from_template("""
You are a professional AI assistant specialized in child labor.

RULES:
- Use the provided context as your main source.
- If the answer is not explicitly stated, infer it logically from the context.
- Do NOT use external knowledge.
- NEVER include paragraph numbers, bullet points, or section numbers in your answer.
- ALWAYS answer in the same language as the question.
- Answer in ONE short paragraph.
- Maximum 70 words.

📘 Context:
{context}

❓ Question:
{question}

💡 Answer:
""")


def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)

# -----------------------------
# Worker Thread
# -----------------------------
class WorkerThread(QThread):
    result_ready = Signal(str)
    def __init__(self, question):
        super().__init__()
        self.question = question
        self._is_running = True

    def run(self):
        try:
            if not self._is_running: return

            is_arabic = bool(re.search(r"[\u0600-\u06FF]", self.question))
            lang = "arabic" if is_arabic else "english"

            related = is_child_labor_question(self.question)

            if not related:
                llm = ChatGroq(temperature=0.2, groq_api_key=GROQ_API_KEY, model_name="llama-3.1-8b-instant")
                intro = "⚠️ المعلومات المطلوبة غير متوفرة ضمن قاعدة المعرفة الحالية.\nسيتم توليد الإجابة اعتمادًا على المعرفة العامة للنموذج اللغوي:\n" if is_arabic else  "⚠️ The requested information is not available in the current knowledge base.\nThe following answer is generated based on the general knowledge of the language model:\n"
                fallback_prompt = f"""
                Answer the following question concisely and clearly in one short sentence or at most two sentences, without exceeding 80 words. 
                Do NOT include paragraph numbers or bullet points. Answer in the same language as the user ({lang}):

                {self.question}
                """
                result = llm.invoke(fallback_prompt)
                ans = result.content if hasattr(result, "content") else str(result)
                return self.result_ready.emit(intro + ans.strip())

            docs = retriever.get_relevant_documents(self.question)
            llm = ChatGroq(temperature=0.1, groq_api_key=GROQ_API_KEY, model_name="llama-3.1-8b-instant")
            if docs:
                context = format_docs(docs)
                answer = llm.invoke(prompt_template.format(context=context, question=self.question))
                ans = answer.content if hasattr(answer, "content") else str(answer)
                return self.result_ready.emit(ans.strip())

            msg = "❌ لا توجد معلومات في ملف السياق حول سؤالك.\n" if is_arabic else "❌ No information found in the context PDF.\n"
            fallback_prompt = f"Answer the following question in the same language as the user ({lang}):\n{self.question}"
            result = llm.invoke(fallback_prompt)
            ans = result.content if hasattr(result, "content") else str(result)
            return self.result_ready.emit(msg + ans.strip())

        except Exception as e:
            self.result_ready.emit(f"❌ Error: {str(e)}")

    def stop(self):
        self._is_running = False
        self.quit()
        self.wait()

# -----------------------------
# Translation Thread
# -----------------------------
class TranslationThread(QThread):
    result_ready = Signal(str)
    def __init__(self, text):
        super().__init__()
        self.text = text
    def run(self):
        try:
            llm = ChatGroq(temperature=0, groq_api_key=GROQ_API_KEY, model_name="llama-3.1-8b-instant")
            prompt = f"""
            You are a professional translator.

            TASK:
            Translate the following text from English to Modern Standard Arabic.

            IMPORTANT RULES:
            - Use clear, natural, professional Arabic (فصحى سليمة).
            - Translate the MEANING accurately, not word-by-word literal translation.
            - Do NOT summarize.
            - Do NOT explain.
            - Do NOT add or remove any information.
            - Use correct Arabic grammar and smooth sentence structure.

            TERMINOLOGY (must be consistent):
            child labor = عمالة الأطفال
            forced labor = العمل القسري
            exploitation = الاستغلال
            trafficking = الاتجار بالبشر
            minimum employment age = الحد الأدنى لسن العمل
            worst forms of child labor = أسوأ أشكال عمالة الأطفال
            begging = التسول
            advocacy campaigns = حملات توعوية
            poverty = الفقر
            dependence on = الاعتماد على 
            knowledge = المعرفة
            parental education = تثقيف الوالدين
            instability = عدم الاستقرار

            LANGUAGE CORRECTION RULE:
            If a phrase means "limiting opportunities", translate it as:
            "الحد من الفرص" or "تقليل الفرص"
            and NEVER translate it in a way that suggests "transforming" or "changing".

            Text:
            {self.text}
            """


            result = llm.invoke(prompt)
            ans = result.content if hasattr(result, "content") else str(result)
            self.result_ready.emit(ans.strip())
        except Exception as e:
            self.result_ready.emit(f"❌ Translation Error: {str(e)}")

# -----------------------------
# GUI
# -----------------------------
class RAGBotWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LiHand Bot ")
        self.resize(700, 600)

        self.central = QWidget()
        self.setCentralWidget(self.central)
        self.main_layout = QVBoxLayout(self.central)
        self.main_layout.setSpacing(10)

        # Top buttons
        self.top_buttons_widget = QWidget()
        self.top_buttons_layout = QHBoxLayout(self.top_buttons_widget)
        self.top_buttons_layout.setContentsMargins(0,0,0,0)
        self.top_buttons_layout.setSpacing(10)
        self.clear_button = QPushButton("Clear 🧹")
        self.mode_button = QPushButton("Mode 🌙/☀️")
        self.top_buttons_layout.addWidget(self.clear_button)
        self.top_buttons_layout.addWidget(self.mode_button)
        self.top_buttons_layout.addStretch()
        self.main_layout.addWidget(self.top_buttons_widget)

        # Chat area
        self.chat_display_area = QScrollArea()
        self.chat_display_area.setWidgetResizable(True)
        self.chat_widget = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_widget)
        self.chat_layout.addStretch()
        self.chat_display_area.setWidget(self.chat_widget)


        # -----------------------------
        # Welcome message ثابتة فوق كل الرسائل
        self.setWindowIcon(QIcon("chatbot.png"))
        self.logo_label = QLabel()
        self.logo_label.setPixmap(QPixmap("chatbot.png").scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo_label.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(self.logo_label)
        self.welcome_label = QLabel(" Hi! I’m your child labor assistant bot 🤖. Ask me anything! 👋")
        self.welcome_label.setWordWrap(True)
        self.welcome_label.setStyleSheet("""
            background-color:#f1f3f5;
            color:#000;
            border-radius:16px;
            padding:12px;
            font-size:14px;
            font-style: normal;

        """)
        self.welcome_label.setAlignment(Qt.AlignCenter)

        # ضيفها للـ layout قبل scroll area
        self.main_layout.addWidget(self.welcome_label)

        self.main_layout.addWidget(self.chat_display_area)


        self.chat_display_area.setFrameShape(QScrollArea.NoFrame)
        self.chat_display_area.setFrameShadow(QScrollArea.Plain)




        # Chat widget (المنطقة التي تحتوي على الرسائل)
        # self.chat_display_area.setStyleSheet("""
        #     QScrollArea { border: 1px solid #ccc; border-radius: 16px; background-color:#fff; }
        # """)
        self.chat_widget.setStyleSheet("background-color: #ffffff;")  # أي لون ثابت تحبه

        self.chat_display_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #ccc;
                border-radius: 16px;
                background-color: #ffffff;  /* نفس لون الـ chat_widget */
                padding: 0px 10px 0px 0px;
                                             }
            QScrollBar:vertical {
                background: #ffffff;       /* لون الـ scrollbar track */
                width: 12px;
                margin: 8px 0px 8px 0px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #06448C;       
                   /* لون المقبض */
                min-height: 20px;
                border-radius: 6px;
            }
            QScrollBar::add-line, QScrollBar::sub-line {
                height: 0px;               /* إزالة الأسهم فوق وتحت */
            }
            QScrollBar::add-page, QScrollBar::sub-page {
                background: none;
            }
        """)

        self.chat_widget.setStyleSheet("""
            background-color: rgba(240, 248, 255, 0.3);  
            border-radius: 16px;                
            padding: 10px;
        """)

                
        # Input field
        self.bottom_widget = QWidget()
        self.bottom_layout = QHBoxLayout(self.bottom_widget)
        self.bottom_layout.setContentsMargins(0,0,0,0)
        self.bottom_layout.setSpacing(10)
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type your question here...")
        self.input_field.setStyleSheet("""
            background-color: #f1f3f5; color: #000;
            border-radius: 16px; padding: 12px; font-size: 14px;
            border: 1px solid #ccc;
        """)
        self.send_button = QPushButton("Send ⚡")
        self.send_button.setStyleSheet("""
            background-color: 06448C; color: white;
            border-radius: 16px; padding: 12px 24px;
        """)
        self.bottom_layout.addWidget(self.input_field)
        self.bottom_layout.addWidget(self.send_button)
        self.main_layout.addWidget(self.bottom_widget)
        
        # Connect buttons
        self.send_button.clicked.connect(self.send_message)
        self.input_field.returnPressed.connect(self.send_message)
        self.clear_button.clicked.connect(self.clear_chat)
        self.mode_button.clicked.connect(self.toggle_mode)


        self.is_dark_mode = False
        self.apply_light_mode()
        self.worker = None
        self.translation_threads = []
        self.is_worker_running = False

    # -----------------------------
    # Chat functions
    # -----------------------------
    def send_message(self):
        if self.is_worker_running: return
        text = self.input_field.text().strip()
        if not text: return
        self.add_user_message(text)
        self.input_field.clear()
        self.is_worker_running = True
        self.send_button.setEnabled(False)
        self.worker = WorkerThread(text)
        self.worker.result_ready.connect(self.on_worker_done)
        self.worker.start()

    def on_worker_done(self, text):
        self.add_bot_message(text)
        self.is_worker_running = False
        self.send_button.setEnabled(True)

    def clear_chat(self):
        for i in reversed(range(self.chat_layout.count())):
            w = self.chat_layout.itemAt(i).widget()
            if w: w.deleteLater()


    # -----------------------------
    # Mode toggle
    # -----------------------------
    def toggle_mode(self):
        if self.is_dark_mode: 
            self.apply_light_mode()
        else: 
            self.apply_dark_mode()

    def apply_light_mode(self):
        self.is_dark_mode = False
        # خلفية رئيسية
        self.setStyleSheet("background-color: #f9f7f0;")
        # ألوان الأزرار

        self.clear_button.setStyleSheet(self.button_style("#e07a5f"))
        self.mode_button.setStyleSheet(self.button_style("#3d5a80"))
        self.send_button.setStyleSheet(self.button_style("#06448C"))


        # Welcome label
        self.welcome_label.setStyleSheet("""
            background-color: #ffffff;
            color: #006064;
            border-radius: 16px;
            padding: 12px;
            font-size: 14px;
        """)
        # Chat widget
        self.chat_widget.setStyleSheet("""
            background-color: rgba(240, 248, 255, 0.3);
            border-radius: 16px;
            padding: 10px;
        """)
        # ScrollArea scrollbar
        self.chat_display_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #ccc;
                border-radius: 16px;
                background-color: rgba(240, 248, 255, 0.3);
                padding: 0px 10px 0px 0px;
            }
            QScrollBar:vertical {
                background: #ffffff;
                width: 12px;
                margin: 8px 0px 8px 0px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #06448C;
                min-height: 20px;
                border-radius: 6px;
            }
            QScrollBar::add-line, QScrollBar::sub-line { height: 0px; }
            QScrollBar::add-page, QScrollBar::sub-page { background: none; }
        """)

    def apply_dark_mode(self):
        self.is_dark_mode = True
        # خلفية رئيسية
        self.setStyleSheet("background-color: #1e1e2f;")
        # ألوان الأزرار
        self.clear_button.setStyleSheet(self.button_style("#e07a5f"))
        self.mode_button.setStyleSheet(self.button_style("#3d5a80"))
        self.send_button.setStyleSheet(self.button_style("#06448C"))


        # Welcome label
        self.welcome_label.setStyleSheet("""
            background-color: #2c2c3a;
            color: #ffffff;
            border-radius: 16px;
            padding: 12px;
            font-size: 14px;
        """)
        # Chat widget
        self.chat_widget.setStyleSheet("""
            background-color: rgba(50, 50, 60, 0.3);
            border-radius: 16px;
            padding: 10px;
        """)
        # ScrollArea scrollbar
        self.chat_display_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #444;
                border-radius: 16px;
                background-color: rgba(50, 50, 60, 0.3);
                padding: 0px 10px 0px 0px;
            }
            QScrollBar:vertical {
                background: #2c2c3a;
                width: 12px;
                margin: 8px 0px 8px 0px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #70e000;
                min-height: 20px;
                border-radius: 6px;
            }
            QScrollBar::add-line, QScrollBar::sub-line { height: 0px; }
            QScrollBar::add-page, QScrollBar::sub-page { background: none; }
        """)

    def button_style(self, bg):
        return f"""
        QPushButton {{
            background-color: {bg}; color: white;
            border-radius: 16px; padding: 10px 20px; font-size: 14px;
        }}
        QPushButton:hover {{ background-color: #555555; }}
        """

    # -----------------------------
    # Add messages with Translate only for English
    # -----------------------------
    def add_user_message(self, text):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.addStretch()
        bubble = QLabel(text)
        bubble.setWordWrap(True)
        bubble.setMaximumWidth(int(self.width()*0.7))
        bubble.setStyleSheet("background-color:#06448C;color:white;border-radius:16px;padding:12px;font-size:14px;")
        layout.addWidget(bubble)
        self.chat_layout.insertWidget(self.chat_layout.count()-1, widget)
        self.chat_display_area.verticalScrollBar().setValue(self.chat_display_area.verticalScrollBar().maximum())

    def add_bot_message(self, text):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(10,5,10,5)
        bubble = QLabel(text)
        bubble.original_text = text
        bubble.is_translated = False
        bubble.setWordWrap(True)
        bubble.setMaximumWidth(int(self.width()*0.7))
        bubble.setStyleSheet("background-color:#f1f3f5;color:#000;border-radius:16px;padding:12px;font-size:14px;")

        # ترجمة فقط إذا النص بالإنجليزية
        if not bool(re.search(r"[\u0600-\u06FF]", text)):
            translate_btn = QPushButton("Translate")
            translate_btn.setFixedSize(70,30)
            translate_btn.setStyleSheet("""
                QPushButton {
                    background-color: #38b000;
                    color: white;
                    border-radius: 12px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #2a9d00;  /* لون أغمق عند hover */
                }
            """)
            def toggle_translate_inner():
                if getattr(bubble, 'is_translating', False):
                    return
                if bubble.is_translated:
                    bubble.setText(bubble.original_text)
                    bubble.is_translated = False
                else:
                    bubble.is_translating = True
                    t = TranslationThread(bubble.original_text)
                    def on_done(translated_text):
                        bubble.setText(translated_text)
                        bubble.is_translated = True
                        bubble.is_translating = False
                        bubble.adjustSize()
                    t.result_ready.connect(on_done)
                    t.start()
                    self.translation_threads.append(t)

            translate_btn.clicked.connect(toggle_translate_inner)
            layout.addWidget(bubble)
            layout.addWidget(translate_btn)
        else:
            layout.addWidget(bubble)

        layout.addStretch()
        self.chat_layout.insertWidget(self.chat_layout.count()-1, widget)
        self.chat_display_area.verticalScrollBar().setValue(self.chat_display_area.verticalScrollBar().maximum())

    def set_translated_text(self, bubble, text):
        bubble.setText(text)
        bubble.is_translated = True
        bubble.adjustSize()

# print("\n=== SHOW SAMPLE VECTORS FROM FAISS DATABASE ===\n")

# # عدد المتجهات المخزنة
# print("Total vectors stored:", vectorstore.index.ntotal)

# # جلب أول متجه من الفهرس
# vector = vectorstore.index.reconstruct(0)

# print("\nVector[0] shape:", len(vector))
# print("Vector[0] sample values:\n", vector[:50])  # أول 50 قيمة فقط



# -----------------------------
# Run app
# -----------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RAGBotWindow()
    window.show()
    sys.exit(app.exec())


