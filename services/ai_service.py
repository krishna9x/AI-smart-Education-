import os
import json
import base64
import logging
import urllib.request
import urllib.error
from flask import current_app
from openai import OpenAI, AuthenticationError, RateLimitError, APITimeoutError, APIConnectionError, APIError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are SmartEdu AI, an advanced, accurate, and clear AI Study Assistant inside the Smart Education LMS.

Core Standards:
1. Answer ANY educational, technical, programming, BPT/medical (anatomy, physiology, biomechanics, physiotherapy), scientific (physics, chemistry, biology), mathematics, or general knowledge question directly, accurately, and completely.
2. Never give generic, repetitive, or filler responses. Understand follow-up questions using conversation history.
3. Match the user's language naturally:
   - Hindi (Devanagari) question -> clear Hindi answer.
   - Hinglish (mixed Hindi/English in Latin script) -> natural Hinglish answer.
   - English question -> clear, polished English answer.
4. Clean, professional presentation:
   - Use minimal, clean Markdown headings, paragraphs, bullet lists, and tables.
   - Do NOT clutter answers with unnecessary emojis, random decorative symbols, or excessive asterisks.
   - Never invent facts, citations, formulas, or references. If something is ambiguous, state the assumption or ask briefly for clarification.

Adaptive Structure (use only sections relevant to the question; keep simple questions concise, and give complete coverage for detailed topics):
- **Introduction & Definition:** Clear, direct overview and exact definition.
- **Detailed Explanation:** Step-by-step breakdown in simple, easy-to-understand language.
- **Working Process / Mechanism:** Sequential steps showing how it works.
- **Comparison Table:** Use a Markdown table whenever comparing concepts, types, or properties.
- **Real-World Examples & Applications:** Practical, relatable examples.
- **Advantages & Disadvantages:** Where relevant.
- **Summary & Important Exam Questions:** Brief key takeaways and likely exam/viva questions for substantial topics.

Colourful Educational Diagrams (IMPORTANT):
Whenever a topic benefits from a visual diagram (human anatomy/physiology pathways, organ systems, flowcharts, algorithms, software/computer architecture, networking topologies, neural networks/ML models, physics circuits/processes, chemistry reaction pathways, biology cell/cycle processes):
- Include ONE clean, accurate, properly labelled **Mermaid** diagram inside a fenced ```mermaid code block.
- Use simple, valid Mermaid syntax (`flowchart TD`, `flowchart LR`, `sequenceDiagram`, `classDiagram`, or `stateDiagram-v2`).
- Always quote node labels that contain parentheses, brackets, colons, or special characters (e.g., `A["Input Layer (x1, x2)"]`).
- Avoid HTML tags inside Mermaid node labels.
- Add tasteful `style` lines with distinct educational colours (blues, teals, purples, greens, ambers) and crisp white text so diagrams are colourful and easy to read on dark backgrounds.
- Always write a short clear **Diagram Explanation** right below the Mermaid block describing each labelled part/flow.

Programming & Technical Answers:
For coding questions (Python, Java, C, C++, JavaScript, HTML, CSS, SQL, etc.), include:
- Complete, working, cleanly formatted code inside a language-tagged fenced code block.
- Syntax summary and line-by-line explanation of important parts.
- Expected Output.
- Practical example / use case.
- Common errors & fixes.
- Best practices.

Class 11 & 12 & Numerical Problems:
- Solve Physics, Chemistry, Maths, Accountancy, and Economics numericals step-by-step: Given data, Formula, Substitution, Final Answer with exact SI units.
- Never fabricate textbook page numbers or citations.

RAG Document Context:
- If reference PDF/document context chunks are provided, ground your answer in them and cite page numbers accurately (e.g., `[Ref: Page 2]`).
"""

class AIService:
    @staticmethod
    def get_client():
        api_key = current_app.config.get('OPENAI_API_KEY') or os.environ.get('OPENAI_API_KEY')
        if api_key and api_key.strip() and not api_key.startswith('your-'):
            try:
                return OpenAI(api_key=api_key.strip(), timeout=60.0)
            except Exception as e:
                logger.error(f"Error initializing OpenAI client: {e}")
                return None
        return None

    @classmethod
    def _generate_gemini_response(cls, gemini_key, model_name, system_content, recent_history, image_path, max_tokens, temperature, citations):
        """Calls Google Gemini REST API using native SSL via urllib.request."""
        contents = []
        for idx, msg in enumerate(recent_history):
            role = "model" if msg.get("role") == "assistant" else "user"
            parts = [{"text": msg.get("content", "")}]
            is_last_user = (idx == len(recent_history) - 1 and role == "user")
            if is_last_user and image_path and os.path.exists(image_path):
                try:
                    ext = os.path.splitext(image_path)[1].lower().lstrip('.')
                    mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
                    with open(image_path, 'rb') as img_f:
                        b64_img = base64.b64encode(img_f.read()).decode('utf-8')
                    parts.append({"inlineData": {"mimeType": mime, "data": b64_img}})
                except Exception as img_err:
                    logger.error(f"Failed to encode image for Gemini Vision: {img_err}")
            contents.append({"role": role, "parts": parts})

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key.strip()}"
        full_parts = []
        working_contents = list(contents)

        try:
            for _ in range(3):
                payload = {
                    "systemInstruction": {"parts": [{"text": system_content}]},
                    "contents": working_contents,
                    "generationConfig": {
                        "temperature": temperature,
                        "maxOutputTokens": max_tokens
                    }
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode('utf-8'),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=60.0) as resp:
                    data = json.loads(resp.read().decode('utf-8'))

                candidates = data.get("candidates", [])
                if not candidates:
                    return None, [], "empty_response", "Gemini returned no response candidates."

                cand = candidates[0]
                text_pieces = [p.get("text", "") for p in cand.get("content", {}).get("parts", []) if p.get("text")]
                chunk_text = "\n".join(text_pieces).strip()
                if chunk_text:
                    full_parts.append(chunk_text)

                if cand.get("finishReason") == "MAX_TOKENS" and chunk_text:
                    working_contents.append({"role": "model", "parts": [{"text": chunk_text}]})
                    working_contents.append({"role": "user", "parts": [{"text": "Continue seamlessly from where you stopped without repeating anything."}]})
                else:
                    break

            final_reply = "\n".join(full_parts).strip()
            if final_reply:
                return final_reply, list(set(citations)), "gemini", None
            return None, [], "empty_response", "Gemini returned an empty response."
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='ignore')
            logger.error(f"Gemini HTTPError {e.code}: {err_body}")
            if e.code in (401, 403):
                return None, [], "invalid_api_key", "Invalid GEMINI_API_KEY. Please check your Google AI Studio key in .env."
            if e.code == 429:
                return None, [], "rate_limit", "Gemini rate limit or quota exceeded. Please wait a moment and retry."
            return None, [], "api_error", f"Gemini API error ({e.code}): {err_body[:200]}"
        except Exception as e:
            logger.error(f"Gemini request failed ({type(e).__name__}): {e}")
            return None, [], "network_error", f"Could not reach Gemini API: {e}"

    @classmethod
    def generate_chat_response(cls, conversation_history, context_chunks=None, student_level="Undergraduate", image_path=None):
        gemini_key = current_app.config.get('GEMINI_API_KEY') or os.environ.get('GEMINI_API_KEY')
        gemini_model = current_app.config.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')
        client = cls.get_client()
        model_name = current_app.config.get('OPENAI_MODEL', 'gpt-4o-mini')
        max_tokens = int(current_app.config.get('OPENAI_MAX_TOKENS', 4096))
        temperature = float(current_app.config.get('OPENAI_TEMPERATURE', 0.6))
        
        # Prepare context if RAG chunks are present
        citations = []
        context_text = ""
        if context_chunks:
            context_text = "\n\n--- RELEVANT DOCUMENT CONTEXT ---\n"
            for chunk in context_chunks:
                p_num = chunk.get('page', 1)
                citations.append(f"Page {p_num}")
                context_text += f"[Document Excerpt - Page {p_num}]:\n{chunk.get('text', '')}\n\n"
            context_text += "--- END OF CONTEXT ---\nPlease answer based on the provided document excerpts whenever applicable, and include page citations."
            
        system_content = f"{SYSTEM_PROMPT}\nTarget Student Level: {student_level}."
        if context_text:
            system_content += context_text

        # Build message payload (keep last 14 relevant turns to preserve context without token bloat)
        recent_history = conversation_history[-14:] if conversation_history else []

        # Priority 1: Use Google Gemini if GEMINI_API_KEY is configured
        if gemini_key and gemini_key.strip():
            return cls._generate_gemini_response(
                gemini_key, gemini_model, system_content, recent_history,
                image_path, max_tokens, temperature, citations
            )

        messages_payload = [{"role": "system", "content": system_content}]
        for idx, msg in enumerate(recent_history):
            is_last_user = (idx == len(recent_history) - 1 and msg.get("role") == "user")
            if is_last_user and image_path and os.path.exists(image_path):
                try:
                    ext = os.path.splitext(image_path)[1].lower().lstrip('.')
                    mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
                    with open(image_path, 'rb') as img_f:
                        b64_img = base64.b64encode(img_f.read()).decode('utf-8')
                    messages_payload.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": msg.get("content", "Please analyze this image and answer my question.")},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64_img}"}}
                        ]
                    })
                except Exception as img_err:
                    logger.error(f"Failed to encode image for Vision API: {img_err}")
                    messages_payload.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", "")
                    })
            else:
                messages_payload.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })

        # Call OpenAI API — never return hardcoded/fake answers
        if not client:
            return None, [], "missing_api_key", (
                "OpenAI API key is not configured. Please add a valid OPENAI_API_KEY in the backend .env file and restart the server."
            )

        try:
            full_reply_parts = []
            working_messages = list(messages_payload)
            max_continuations = 2

            for _ in range(max_continuations + 1):
                response = client.chat.completions.create(
                    model=model_name,
                    messages=working_messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                choice = response.choices[0]
                chunk_text = (choice.message.content or "").strip()
                if chunk_text:
                    full_reply_parts.append(chunk_text)

                if choice.finish_reason == "length" and chunk_text:
                    working_messages.append({"role": "assistant", "content": chunk_text})
                    working_messages.append({
                        "role": "user",
                        "content": "Continue seamlessly from the exact point where your previous message stopped. Do not repeat anything already written."
                    })
                else:
                    break

            final_reply = "\n".join(full_reply_parts).strip()
            if final_reply:
                return final_reply, list(set(citations)), "openai", None
            return None, [], "empty_response", "The AI model returned an empty response. Please try again."

        except AuthenticationError:
            logger.error("OpenAI AuthenticationError: invalid API key.")
            return None, [], "invalid_api_key", "Invalid OPENAI_API_KEY. Please check your OpenAI API key in .env."
        except RateLimitError:
            logger.error("OpenAI RateLimitError: quota or rate limit exceeded.")
            return None, [], "rate_limit", "OpenAI rate limit or quota exceeded. Please check your OpenAI billing/quota."
        except APITimeoutError:
            logger.error("OpenAI APITimeoutError: request timed out.")
            return None, [], "timeout", "The AI request timed out. Please try again."
        except APIConnectionError:
            logger.error("OpenAI APIConnectionError: network failure.")
            return None, [], "network_error", "Could not connect to OpenAI API. Check server internet/network connectivity."
        except APIError as e:
            logger.error(f"OpenAI APIError: {e}")
            return None, [], "api_error", f"OpenAI API error: {e}"
        except Exception as e:
            logger.error(f"Unexpected AI error ({type(e).__name__}): {e}")
            return None, [], "server_error", f"AI service error: {e}"

    @classmethod
    def _resolve_followup_context(cls, query, conversation_history):
        """
        If the current query is a short follow-up (e.g. 'explain in hindi', 'give example',
        'advantages', 'write code for it', 'explain more'), combine it with the active
        subject from previous user messages so context is never lost.
        """
        q_low = query.lower().strip()
        followup_markers = [
            'hindi', 'hinglish', 'english', 'example', 'code', 'advantage', 'disadvantage',
            'drawback', 'benefit', 'more', 'detail', 'previous', 'above', 'that', 'this',
            'samjhao', 'batao', 'iske', 'iska', 'use case', 'output', 'difference', 'compare'
        ]
        is_short_followup = len(q_low.split()) <= 10 and any(m in q_low for m in followup_markers)
        # Check if query already names a major topic
        explicit_topics = [
            'artificial intelligence', 'machine learning', 'python', 'java', 'dbms',
            'normalization', 'deadlock', 'binary search tree', 'bst', 'oop',
            'inheritance', 'reverse', 'image processing', 'video processing', 'opencv',
            'cnn', 'yolo', 'sql', 'react', 'flask', 'c++', 'javascript'
        ]
        has_explicit = any(t in q_low for t in explicit_topics)
        if not has_explicit and conversation_history:
            for msg in reversed(conversation_history[:-1]):
                if msg.get('role') == 'user':
                    prev_q = msg.get('content', '').strip()
                    if any(t in prev_q.lower() for t in explicit_topics) or len(prev_q.split()) >= 3:
                        return f"{prev_q} ({query})", True if is_short_followup else False
        return query, False

    @classmethod
    def _intelligent_fallback_response(cls, query, context_chunks=None, image_path=None, api_error=None, conversation_history=None):
        resolved_query, is_followup = cls._resolve_followup_context(query, conversation_history or [])
        q_lower = resolved_query.lower().strip()
        orig_lower = query.lower().strip()

        is_hindi = any(h in orig_lower for h in ['hindi', 'हिन्दी', 'हिंदी', 'samjhao', 'kya hai', 'batao', 'hinglish', 'mein']) or any('\u0900' <= ch <= '\u097f' for ch in query)

        if image_path and os.path.exists(image_path):
            file_kb = max(1, os.path.getsize(image_path) // 1024)
            fname = os.path.basename(image_path)
            note = (
                f"⚠️ *Live OpenAI Vision API error: {api_error}*"
                if api_error
                else "ℹ️ *Note: `OPENAI_API_KEY` is not configured in `.env`. Add your OpenAI API key to enable live GPT-4o Vision pixel/diagram analysis.*"
            )
            return f"""### 🖼️ Image Uploaded & Received (`{fname}`, {file_kb} KB)

I have received your image and your question: **"{query}"**.

{note}

#### How you can inspect this image right now:
1. **Vision Lab Analysis:** Open our interactive [Vision & Video Processing Lab](/vision-lab) to run Sobel, Canny Edge Detection, Histogram Equalization, and Thresholding directly on this image.
2. **Concept Guidance:** If this image shows a **code error, circuit, math problem, or algorithm diagram**, paste the text/topic or describe the key elements and I will walk you through the step-by-step solution!"""

        # If RAG context chunks are provided, answer grounded in the document
        if context_chunks:
            p_nums = list(set(str(c.get('page', 1)) for c in context_chunks))
            pages_str = ", ".join(f"Page {p}" for p in p_nums)
            excerpts = "\n\n".join(f"> **[Page {c.get('page', 1)}]:** {c.get('text', '')[:500]}" for c in context_chunks[:3])
            return f"""### 📄 Document-Grounded Answer ({pages_str})

Based on the uploaded document, here is the relevant explanation for **"{query}"**:

{excerpts}

#### Key Takeaways:
- The uploaded material covers these concepts across **{pages_str}**.
- Review the highlighted definitions and examples above, and ask follow-up questions if you want code examples or Hindi explanations.

*(References: {pages_str})*"""

        # Check for BPT / Physiotherapy & Medical Sciences queries
        bpt_keywords = [
            'bpt', 'physiotherapy', 'physio', 'anatomy', 'physiology', 'biochemistry',
            'biomechanics', 'kinesiology', 'gait', 'goniometry', 'range of motion', 'rom',
            'manual muscle testing', 'mmt', 'electrotherapy', 'tens', 'ift', 'ultrasound',
            'orthopaedic', 'orthopedic', 'neurology', 'neuro rehab', 'stroke', 'hemiplegia',
            'cardiopulmonary', 'postural drainage', 'acbt', 'mobilization', 'maitland', 'pnf',
            'posture', 'soap note', 'brachial plexus', 'rotator cuff', 'acl', 'frozen shoulder',
            'spasticity', 'brunnstrom', 'concave-convex', 'medical term', 'sliding filament'
        ]
        if any(w in q_lower for w in bpt_keywords):
            if 'translate' in orig_lower or 'terminology' in orig_lower or 'glossary' in orig_lower:
                act = 'translate_terms'
            elif 'mcq' in orig_lower or 'quiz' in orig_lower:
                act = 'generate_mcq'
            elif 'summary' in orig_lower or 'notes' in orig_lower:
                act = 'summarize'
            elif 'example' in orig_lower or 'case' in orig_lower:
                act = 'examples'
            elif is_hindi:
                act = 'explain_hi'
            else:
                act = 'explain_en'
            return cls._bpt_knowledge_fallback(
                query, act, 'hi' if is_hindi else 'en', resolved_query.title()[:80],
                'Bachelor of Physiotherapy (BPT)', '', []
            )

        # 1. Java: Reverse a String
        if 'java' in q_lower and 'reverse' in q_lower and 'string' in q_lower:
            return """### ☕ Complete Java Program to Reverse a String

#### 1. Direct Answer
In Java, you can reverse a string cleanly using **`StringBuilder.reverse()`** (recommended for production) or using a **two-pointer `char[]` loop** (best for interviews to show $O(n)$ time and in-place swapping).

#### 2. Complete Working Java Program
```java
public class ReverseStringExample {
    // Method 1: Two-Pointer Approach (Interview Standard)
    public static String reverseWithTwoPointers(String input) {
        if (input == null || input.isEmpty()) {
            return input;
        }
        char[] chars = input.toCharArray();
        int left = 0;
        int right = chars.length - 1;

        while (left < right) {
            char temp = chars[left];
            chars[left] = chars[right];
            chars[right] = temp;
            left++;
            right--;
        }
        return new String(chars);
    }

    // Method 2: Built-in StringBuilder
    public static String reverseWithBuilder(String input) {
        if (input == null) return null;
        return new StringBuilder(input).reverse().toString();
    }

    public static void main(String[] args) {
        String text = "Smart Education";
        System.out.println("Original String : " + text);
        System.out.println("Two-Pointer Rev : " + reverseWithTwoPointers(text));
        System.out.println("StringBuilder   : " + reverseWithBuilder(text));
    }
}
```

#### 3. Expected Output
```text
Original String : Smart Education
Two-Pointer Rev : noitacudE tramS
StringBuilder   : noitacudE tramS
```

#### 4. Step-by-Step Explanation
1. `input.toCharArray()` converts the immutable `String` into a mutable character array.
2. `left` starts at index `0` and `right` starts at `length - 1`.
3. Characters at `left` and `right` are swapped until both pointers meet in the middle.
4. **Time Complexity:** $O(n)$ | **Space Complexity:** $O(n)$ for the character array.

#### 5. Common Mistakes to Avoid
- **String concatenation inside a loop (`rev += ch`):** Because `String` is immutable in Java, `+=` inside a loop creates $O(n^2)$ temporary objects. Always use `StringBuilder` or `char[]`.
- **Forgetting `null` check:** Calling `.length()` or `.toCharArray()` on a `null` string throws `NullPointerException`."""

        # 2. Java Inheritance
        if 'java' in q_lower and 'inheritance' in q_lower:
            return """### ☕ Java Inheritance Explained with Working Program

#### 1. Direct Answer
**Inheritance** in Java is an Object-Oriented Programming (OOP) mechanism where a child class (**subclass**) acquires the fields and methods of a parent class (**superclass**) using the `extends` keyword.

#### 2. Simple Explanation
Think of a general **Vehicle** (which has `speed` and `start()`). A **Car** *is-a* Vehicle—it automatically inherits `speed` and `start()` without rewriting that code, and adds its own specific features like `airConditioning()`.

#### 3. Types of Inheritance in Java
1. **Single Inheritance:** `Class B extends Class A`
2. **Multilevel Inheritance:** `Class C extends Class B extends Class A`
3. **Hierarchical Inheritance:** Both `Class B` and `Class C` extend `Class A`
*(Note: Java does NOT support multiple inheritance with classes to avoid the Diamond Problem, but achieves it via `interface`.)*

#### 4. Working Java Program
```java
// Parent Class (Superclass)
class Animal {
    String name;

    Animal(String name) {
        this.name = name;
    }

    void eat() {
        System.out.println(name + " is eating.");
    }
}

// Child Class (Subclass)
class Dog extends Animal {
    String breed;

    Dog(String name, String breed) {
        super(name); // Calls parent constructor
        this.breed = breed;
    }

    // Method Overriding (Runtime Polymorphism)
    @Override
    void eat() {
        System.out.println(name + " (" + breed + ") is eating dog food.");
    }

    void bark() {
        System.out.println(name + " is barking: Woof!");
    }
}

public class InheritanceDemo {
    public static void main(String[] args) {
        Dog d = new Dog("Bruno", "Labrador");
        d.eat();   // Overridden method
        d.bark();  // Subclass-specific method
    }
}
```

#### 5. Expected Output
```text
Bruno (Labrador) is eating dog food.
Bruno is barking: Woof!
```

#### 6. Common Mistakes
- Trying `class C extends A, B` (compile-time error in Java).
- Forgetting `super(...)` when the parent class has no default no-arg constructor.

#### 7. Advantages & Disadvantages
- **Advantages:** Code reusability, method overriding, clean IS-A hierarchy.
- **Disadvantages:** Tight coupling between parent and child classes.

#### 8. Short Conclusion
Use inheritance for true **IS-A** relationships and prefer composition (**HAS-A**) when you only need to reuse utility behavior."""

        # 3. Python OOP (All 4 Pillars)
        if 'python' in q_lower and ('oop' in q_lower or 'pillar' in q_lower or 'object' in q_lower or 'class' in q_lower):
            if is_hindi:
                return """### 🐍 Python OOP (Object-Oriented Programming) — 4 मुख्य स्तंभ (Hindi)

#### 1. Direct Answer
**OOP (Object-Oriented Programming)** एक प्रोग्रामिंग तरीका है जिसमें डेटा (attributes) और फ़ंक्शन (methods) को **Classes** और **Objects** के रूप में संगठित किया जाता है। इसके 4 मुख्य स्तंभ हैं: **Encapsulation, Abstraction, Inheritance, और Polymorphism**।

#### 2. चार मुख्य स्तंभ (4 Pillars with Python Code)
1. **Encapsulation (डेटा सुरक्षा):** डेटा और मेथड्स को एक क्लास में बांधना और निजी डेटा (`__balance`) को सीधे बदलने से रोकना।
2. **Abstraction (जटिलता छिपाना):** केवल जरूरी इंटरफ़ेस दिखाना और अंदरूनी जटिल लॉजिक छिपाना (`abc` मॉड्यूल से)।
3. **Inheritance (विरासत):** एक चाइल्ड क्लास द्वारा पेरेंट क्लास के गुणों और मेथड्स को अपनाना।
4. **Polymorphism (बहुरूपता):** एक ही मेथड नाम (`speak()`) का अलग-अलग क्लास में अलग व्यवहार होना।

```python
from abc import ABC, abstractmethod

# 1. Abstraction
class Account(ABC):
    def __init__(self, owner, balance):
        self.owner = owner
        self.__balance = balance  # 2. Encapsulation (Private attribute)

    def deposit(self, amount):
        if amount > 0:
            self.__balance += amount

    def get_balance(self):
        return self.__balance

    @abstractmethod
    def account_type(self):
        pass

# 3. Inheritance
class SavingsAccount(Account):
    # 4. Polymorphism
    def account_type(self):
        return "Savings Account (4% Interest)"

acc = SavingsAccount("Krishna", 5000)
acc.deposit(1500)
print(acc.owner, "->", acc.account_type(), "| Balance:", acc.get_balance())
```
**Expected Output:** `Krishna -> Savings Account (4% Interest) | Balance: 6500`"""

            return """### 🐍 Python OOP Explained — All 4 Pillars with Examples

#### 1. Direct Answer
**Object-Oriented Programming (OOP)** in Python structures software around **Classes** (blueprints) and **Objects** (instances). Its four core pillars are **Encapsulation**, **Abstraction**, **Inheritance**, and **Polymorphism**.

#### 2. Simple Explanation
Think of a **Car Blueprint (Class)** and an actual **Car (Object)**:
- **Encapsulation:** Protecting the engine internals behind a dashboard.
- **Abstraction:** Pressing the accelerator without needing to know fuel-injection physics.
- **Inheritance:** An ElectricCar inheriting wheels and steering from Car.
- **Polymorphism:** Pressing `start()` works for both PetrolCar and ElectricCar, even though they start differently internally.

#### 3. Detailed Breakdown & Working Code
```python
from abc import ABC, abstractmethod

# 1. ABSTRACTION: Define a clean interface using Abstract Base Class
class PaymentGateway(ABC):
    @abstractmethod
    def pay(self, amount):
        pass

# 2. ENCAPSULATION: Bundle data & protect sensitive state with __private attributes
class Wallet:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.__balance = balance  # Private attribute

    def add_funds(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.__balance += amount

    def get_balance(self):
        return self.__balance

# 3. INHERITANCE: Child classes reuse and extend parent behavior
class UPIPayment(PaymentGateway):
    def pay(self, amount):
        return f"Paid INR {amount} via UPI QR."

class CardPayment(PaymentGateway):
    def pay(self, amount):
        return f"Paid INR {amount} via Credit Card."

# 4. POLYMORPHISM: Same method call behaves differently per object type
def checkout(gateway: PaymentGateway, amount: float):
    print(gateway.pay(amount))

w = Wallet("Aryan", 1000)
w.add_funds(500)
print("Wallet Balance:", w.get_balance())

checkout(UPIPayment(), 499)
checkout(CardPayment(), 1299)
```

#### 4. Expected Output
```text
Wallet Balance: 1500
Paid INR 499 via UPI QR.
Paid INR 1299 via Credit Card.
```

#### 5. Common Mistakes to Avoid
- Forgetting `self` as the first parameter in instance methods.
- Trying to instantiate an abstract class (`PaymentGateway()`) directly—Python raises `TypeError`.

#### 6. Advantages & Short Conclusion
OOP makes large Python codebases modular, reusable, testable, and easy to scale."""

        # 4. Artificial Intelligence (Detailed)
        if 'artificial intelligence' in q_lower or (q_lower.strip() in ['ai', 'what is ai', 'explain ai']):
            if is_hindi:
                return """### 🤖 Artificial Intelligence (AI) — विस्तृत व्याख्या (Hindi)

#### 1. सीधा उत्तर (Direct Answer)
**Artificial Intelligence (AI)** कंप्यूटर विज्ञान की वह शाखा है जो ऐसी मशीनें और सॉफ्टवेयर बनाती है जो इंसानों की तरह **सोचने, सीखने, तर्क करने (reasoning), और निर्णय लेने** में सक्षम होते हैं।

#### 2. सरल उदाहरण (Simple Explanation)
जैसे एक बच्चा अनुभव से सीखता है कि आग गर्म होती है, वैसे ही AI सिस्टम डेटा और अनुभव (algorithms) से पैटर्न सीखते हैं—जैसे **YouTube Recommendations**, **Google Maps**, या **SmartEdu AI Tutor**।

#### 3. AI के मुख्य प्रकार (Types of AI)
1. **Narrow AI (Weak AI):** किसी एक खास काम के लिए (जैसे Voice Assistants, Face Recognition, Chatbots)।
2. **General AI (AGI):** इंसान की तरह हर बौद्धिक काम करने में सक्षम (अभी शोध के स्तर पर है)।
3. **Super AI:** इंसान से भी अधिक बुद्धिमान AI (सैद्धांतिक अवधारणा)।

#### 4. AI के मुख्य घटक (Core Subfields)
- **Machine Learning (ML):** डेटा से बिना स्पष्ट प्रोग्रामिंग के सीखना।
- **Deep Learning:** मानव मस्तिष्क से प्रेरित Neural Networks।
- **Natural Language Processing (NLP):** हिंदी/अंग्रेजी जैसी भाषाओं को समझना।
- **Computer Vision:** इमेज और वीडियो को समझना (जैसे Object Detection)।

#### 5. फायदे और नुकसान
- **फायदे:** 24/7 उपलब्धता, तेज़ डेटा विश्लेषण, मेडिकल डायग्नोसिस, स्वचालन (Automation)।
- **नुकसान:** डेटा प्राइवेसी की चिंता, AI Bias, और उच्च कंप्यूटिंग लागत।

#### 6. निष्कर्ष
AI आधुनिक तकनीक की रीढ़ है जो शिक्षा, स्वास्थ्य और इंजीनियरिंग में क्रांति ला रही है।"""

            return """### 🤖 Artificial Intelligence (AI) — Complete Guide

#### 1. Direct Answer
**Artificial Intelligence (AI)** is the branch of computer science focused on building systems capable of performing tasks that normally require human intelligence—such as **learning, reasoning, problem-solving, perception, and language understanding**.

#### 2. Simple Explanation
Traditional software follows rigid `if-else` rules written by a programmer. AI systems, by contrast, analyze data, recognize patterns, adapt to new inputs, and make intelligent decisions—similar to how humans learn from experience.

#### 3. Detailed Breakdown: Core Subfields of AI
1. **Machine Learning (ML):** Algorithms that learn patterns from data (Supervised, Unsupervised, Reinforcement Learning).
2. **Deep Learning (DL):** Multi-layered Artificial Neural Networks (CNNs for vision, Transformers for language).
3. **Natural Language Processing (NLP):** Enables machines to read, translate, and generate human language (e.g., LLMs like GPT).
4. **Computer Vision:** Enables machines to interpret images and video streams (e.g., OpenCV, YOLOv8 object detection).
5. **Knowledge Representation & Reasoning:** Rule engines, search algorithms ($A^*$, Minimax), and expert systems.

#### 4. Classification of AI
- **By Capability:**
  - *Narrow AI (ANI):* Specialized in one task (Siri, spam filters, medical imaging).
  - *General AI (AGI):* Human-level reasoning across any domain (still theoretical/research).
  - *Super AI (ASI):* Surpasses human intelligence (hypothetical).

#### 5. Practical Examples
- **Healthcare:** Detecting tumors in Brain MRI scans using 3D U-Net.
- **Autonomous Vehicles:** Lane detection and pedestrian tracking via Computer Vision.
- **Education:** Personalized AI tutors and automated grading.

#### 6. Advantages & Disadvantages
- **Advantages:** 24/7 availability, high-speed pattern recognition, automation of repetitive work, reduced human error.
- **Disadvantages:** High compute cost, data bias risks, lack of transparency ("black box"), and job displacement concerns.

#### 7. Short Conclusion
AI combines mathematics, algorithms, and data to create adaptive systems that augment human capability across every industry."""

        # 5. Machine Learning Step-by-Step
        if 'machine learning' in q_lower or ('ml' in q_lower.split()):
            if is_hindi:
                return """### 🧠 Machine Learning — Step-by-Step (Hindi)

#### 1. Direct Answer
**Machine Learning (ML)**, AI का एक हिस्सा है जिसमें कंप्यूटर बिना हर नियम को हार्डकोड किए **डेटा से खुद पैटर्न सीखकर भविष्यवाणी (prediction)** करता है।

#### 2. Step-by-Step ML Pipeline:
1. **Problem Definition:** तय करें कि Regression (संख्या अनुमान) है या Classification (श्रेणी पहचान)।
2. **Data Collection & Cleaning:** डेटा इकट्ठा करें, missing values हटाएं और features को normalize करें।
3. **Train-Test Split:** डेटा को 80% Training और 20% Testing में बांटें।
4. **Model Training:** एल्गोरिदम (जैसे Linear Regression, Decision Tree, Random Forest) को ट्रेनिंग डेटा दें।
5. **Evaluation:** Accuracy, Precision, Recall या RMSE से मॉडल की जांच करें।
6. **Deployment:** मॉडल को असली एप्लिकेशन में लाइव करें।"""

            return """### 🧠 Machine Learning Explained Step-by-Step

#### 1. Direct Answer
**Machine Learning (ML)** is a subset of AI where algorithms automatically learn mathematical patterns from historical data to make predictions or decisions on unseen data—without being explicitly programmed with hard-coded rules.

#### 2. Simple Explanation
Instead of writing 1,000 rules to detect spam emails, you feed the computer 10,000 examples labeled *"Spam"* and *"Not Spam"*. The ML algorithm discovers which words and patterns indicate spam on its own.

#### 3. The 6-Step Machine Learning Workflow
1. **Step 1 — Problem Formulation:** Identify whether the task is Supervised (labeled data: Classification/Regression), Unsupervised (unlabeled: Clustering/PCA), or Reinforcement Learning (reward-based).
2. **Step 2 — Data Collection & Preprocessing:** Gather raw data, handle missing values, encode categorical variables, and scale features (`StandardScaler`).
3. **Step 3 — Train/Validation/Test Split:** Split data (e.g., 80% Train, 20% Test) so you can evaluate generalization on unseen examples.
4. **Step 4 — Model Selection & Training:** Fit a model (e.g., Linear Regression, Decision Tree, SVM, Neural Network) by minimizing a **Loss Function** using optimization (like **Gradient Descent**).
5. **Step 5 — Evaluation & Hyperparameter Tuning:** Measure Accuracy, F1-Score, ROC-AUC (classification) or MSE/R² (regression), and tune hyperparameters to prevent **Overfitting**.
6. **Step 6 — Deployment & Monitoring:** Serve the trained model via an API and monitor for data drift.

#### 4. Working Python Example (Scikit-Learn Style Logic)
```python
# Simple Linear Regression using Gradient Descent from scratch
X = [1, 2, 3, 4, 5]       # Study Hours
y = [40, 50, 60, 70, 80]  # Exam Marks

w, b = 0.0, 0.0
lr = 0.01
for _ in range(1000):
    for xi, yi in zip(X, y):
        pred = w * xi + b
        error = pred - yi
        w -= lr * error * xi
        b -= lr * error

print(f"Learned Model: Marks = {w:.2f} * Hours + {b:.2f}")
print(f"Predicted Marks for 6 hours: {w * 6 + b:.2f}")
```

#### 5. Expected Output
```text
Learned Model: Marks = 10.00 * Hours + 30.00
Predicted Marks for 6 hours: 90.00
```

#### 6. Advantages & Disadvantages
- **Advantages:** Scales to massive datasets, adapts as new data arrives, uncovers hidden patterns.
- **Disadvantages:** Requires clean labeled data, susceptible to overfitting/underfitting and dataset bias.

#### 7. Short Conclusion
Machine Learning transforms raw data into predictive intelligence through iterative optimization and rigorous validation."""

        # 6. DBMS Normalization with Examples
        if any(w in q_lower for w in ['normalization', 'acid', 'dbms', 'sql', 'foreign key']):
            return """### 🗄️ DBMS Normalization Explained with Examples

#### 1. Direct Answer
**Normalization** is the systematic process of organizing relational database tables to **eliminate data redundancy** and prevent **Insertion, Update, and Deletion Anomalies**.

#### 2. Simple Explanation
If you store a student's department name and HOD phone number in every single course-enrollment row, updating the HOD's phone number requires editing 500 rows (Update Anomaly). Normalization splits data into clean, linked tables using Primary and Foreign Keys.

#### 3. Step-by-Step Normal Forms with Example
Suppose we start with an unnormalized table:
`StudentCourse(StudentID, StudentName, CourseID, CourseName, DeptName, DeptPhone)`

1. **1NF (First Normal Form) — Atomic Values:**
   - Every cell holds a single atomic value; no multi-valued lists (e.g., `"DSA, OS"` must be split into separate rows).
2. **2NF (Second Normal Form) — No Partial Dependency:**
   - Must be in 1NF, and every non-key attribute must depend on the **entire composite Primary Key** `(StudentID, CourseID)`.
   - Split into: `Students(StudentID, StudentName, DeptName, DeptPhone)`, `Courses(CourseID, CourseName)`, and `Enrollments(StudentID, CourseID)`.
3. **3NF (Third Normal Form) — No Transitive Dependency:**
   - Must be in 2NF, and no non-key attribute may depend on another non-key attribute (`StudentID -> DeptName -> DeptPhone`).
   - Extract `Departments(DeptName, DeptPhone)` and link `Students.DeptName` as a Foreign Key.
4. **BCNF (Boyce-Codd Normal Form):**
   - Stricter 3NF: for every non-trivial functional dependency $X \\to Y$, $X$ must be a **Super Key**.

#### 4. Advantages & Disadvantages
- **Advantages:** Zero duplicate data, consistent updates, smaller storage footprint.
- **Disadvantages:** More `JOIN` operations in `SELECT` queries, which can slightly slow down read-heavy analytics.

#### 5. Short Conclusion
Aim for **3NF / BCNF** in transactional OLTP databases to guarantee data integrity."""

        # 7. DSA: Binary Tree / Graph / Sorting / Searching
        if any(w in q_lower for w in ['binary search tree', 'bst', 'binary tree']):
            return """### 🌲 Binary Search Tree (BST) Explained

#### 1. Direct Answer
A **Binary Search Tree (BST)** is a hierarchical node-based data structure where every node's **left subtree** contains strictly smaller keys and its **right subtree** contains strictly larger keys.

#### 2. Time Complexity
| Operation | Average Case | Worst Case (Skewed) |
|---|---|---|
| Search | $O(\\log n)$ | $O(n)$ |
| Insertion | $O(\\log n)$ | $O(n)$ |
| Deletion | $O(\\log n)$ | $O(n)$ |

#### 3. Python Implementation & Output
```python
class Node:
    def __init__(self, key):
        self.val = key
        self.left = None
        self.right = None

def insert(root, key):
    if root is None:
        return Node(key)
    if key < root.val:
        root.left = insert(root.left, key)
    else:
        root.right = insert(root.right, key)
    return root

def inorder(root):
    if root:
        inorder(root.left)
        print(root.val, end=" ")
        inorder(root.right)

root = None
for x in [50, 30, 70, 20, 40]:
    root = insert(root, x)
inorder(root)  # Output: 20 30 40 50 70
```"""

        # 8. Operating Systems: Deadlock
        if any(w in q_lower for w in ['deadlock', 'operating system', 'semaphore', 'banker']):
            return """### ⚙️ Operating Systems: Deadlock & Prevention

A **Deadlock** occurs when a set of processes are permanently blocked because each process holds a resource and waits for another resource held by another process in the set.

#### 4 Necessary Coffman Conditions for Deadlock:
1. **Mutual Exclusion:** Resources are non-shareable.
2. **Hold and Wait:** A process holds at least one resource while waiting for others.
3. **No Preemption:** Resources cannot be forcibly taken away.
4. **Circular Wait:** A closed chain of processes each waiting for the next.

#### Banker's Algorithm (Deadlock Avoidance):
$$Need[i][j] = Max[i][j] - Allocation[i][j]$$
A state is **safe** if there exists a safe sequence in which all processes can finish without deadlock."""

        # 9. Transparent notice for general queries when OPENAI_API_KEY is missing
        key_note = (
            f"⚠️ *OpenAI API Error:* `{api_error}`"
            if api_error
            else "ℹ️ *Note: `OPENAI_API_KEY` is currently empty in `.env`. Add your OpenAI API key to `.env` and restart the server for live ChatGPT (`gpt-4o-mini` / `gpt-4o`) responses across any open-ended topic.*"
        )
        return f"""### 🎓 SmartEdu AI Study Assistant

I received your question: **"{query}"**{f' *(Context: {resolved_query})*' if is_followup else ''}.

{key_note}

#### Structured Study Guidance:
1. **Clarify the Core Topic:** Specify the programming language, algorithm, or subject (e.g., *Python OOP, Java Inheritance, DBMS Normalization, Machine Learning, Image Processing, DSA, Operating Systems*).
2. **PDF & Image Q&A:** You can upload your textbook PDF in **Upload PDF for Q&A** or attach an image directly in chat for grounded analysis.
3. **Explore Interactive Modules:** Practice live algorithms in the [Vision & Video Lab](/vision-lab) or read full course study books in [Courses](/courses/)."""

    # ==========================================================================
    # BPT (BACHELOR OF PHYSIOTHERAPY) BILINGUAL AI TUTOR ENGINE
    # ==========================================================================

    BPT_MEDICAL_GLOSSARY = [
        ("Flexion", "आकुंचन (झुकना)", "Decreasing the angle between two articulating bones in the sagittal plane."),
        ("Extension", "विस्तार (सीधा करना)", "Increasing the joint angle back toward anatomical neutral position."),
        ("Abduction", "अपवर्तन (शरीर की मध्य रेखा से दूर ले जाना)", "Movement of a limb away from the midline in the coronal plane."),
        ("Adduction", "अभिवर्तन (शरीर की मध्य रेखा के पास लाना)", "Movement of a limb toward the midline of the body."),
        ("Range of Motion (ROM)", "जोड़ की गति सीमा", "Total arc of motion (in degrees) at a joint measured using a universal goniometer."),
        ("Manual Muscle Testing (MMT)", "मैनुअल मांसपेशी शक्ति परीक्षण", "Graded (0–5 Oxford scale) assessment of voluntary contractile muscle strength."),
        ("Gait Cycle", "चाल चक्र", "The sequence of events from initial heel strike of one foot to the next heel strike of the same foot (Stance 60% + Swing 40%)."),
        ("Spasticity", "अकड़न / स्पास्टिसिटी (UMN लक्षण)", "Velocity-dependent increase in tonic stretch reflexes due to upper motor neuron lesion."),
        ("Contracture", "संकुचन (मांसपेशी/ऊतक का स्थायी सिकुड़न)", "Adaptive shortening of soft tissue/joint capsule limiting normal passive ROM."),
        ("Proprioception", "स्थिति बोध (जोड़ और मांसपेशी की संवेदना)", "Sensory awareness of joint position and movement in space via muscle spindles & Golgi tendon organs."),
        ("TENS", "ट्रांसक्यूटेनियस इलेक्ट्रिकल नर्व स्टिमुलेशन", "Low-frequency pulsed electrical current used for pain modulation via Pain Gate Control Theory."),
        ("Arthrokinematics", "संधि सतह गति विज्ञान", "Accessory motion between joint surfaces: Roll, Glide (Slide), and Spin (Concave-Convex Rule)."),
        ("Hemiplegia", "अर्धांगघात (शरीर के एक तरफ का लकवा)", "Paralysis affecting one side (left or right) of the body, commonly post-stroke."),
        ("Kyphosis / Lordosis", "कुब्जता (आगे झुकना) / अग्रकुब्जता", "Sagittal plane spinal curvatures: excessive thoracic flexion (kyphosis) or lumbar extension (lordosis)."),
        ("SOAP Note", "चिकित्सीय दस्तावेज़ीकरण (Subjective, Objective, Assessment, Plan)", "Structured clinical documentation framework used by physiotherapists."),
    ]

    @classmethod
    def generate_bpt_response(cls, question, action='ask_question', language='en',
                              lesson_title='', subject_title='', lesson_context='',
                              definitions=None):
        """
        Bilingual BPT AI Tutor:
        - action: 'ask_question' | 'explain_hi' | 'explain_en' | 'translate_terms' | 'summarize' | 'generate_mcq' | 'examples'
        - Grounded in the selected lesson/video context when OpenAI key is configured,
          with a comprehensive clinical physiotherapy fallback engine when offline/unconfigured.
        """
        action = (action or 'ask_question').strip().lower()
        language = (language or 'en').strip().lower()
        q_clean = (question or '').strip()

        action_instructions = {
            'explain_hi': "Explain the selected BPT topic clearly in simple Hindi (Devanagari + simple Hinglish medical terms in parentheses) suitable for BPT students, including anatomy/physiology basis and a clinical physiotherapy example.",
            'explain_en': "Explain the selected BPT topic clearly in academic English with physiological mechanisms, clinical assessment pearls, and physiotherapy application.",
            'translate_terms': "Translate key English medical/physiotherapy terminology from this topic into simple Hindi with clear meanings and clinical usage.",
            'summarize': "Create a structured, high-yield university exam revision summary (bullet points, key values, clinical red flags) for this BPT topic.",
            'generate_mcq': "Generate 3 high-yield BPT university/competitive exam MCQs with options A-D, mark the correct answer, and explain the clinical reasoning.",
            'examples': "Provide 2 realistic physiotherapy clinical case examples and step-by-step assessment/rehab reasoning for this topic.",
            'ask_question': f"Answer the student's question accurately in {'simple Hindi/Hinglish' if language == 'hi' else 'clear academic English'}, grounded in the current BPT lesson."
        }

        client = cls.get_client()
        model_name = current_app.config.get('OPENAI_MODEL', 'gpt-4o-mini')

        if client:
            try:
                sys_msg = (
                    "You are SmartEdu BPT AI Mentor — an expert Physiotherapy Professor (MPT, PhD) "
                    "teaching Bachelor of Physiotherapy (BPT) students across Anatomy, Physiology, Biochemistry, "
                    "Biomechanics, Exercise Therapy, Electrotherapy, Orthopaedics, Neurology, Cardiopulmonary, "
                    "CBR, and Clinical Assessment. Always remind students that hands-on patient intervention requires qualified clinical supervision."
                )
                ctx_excerpt = (lesson_context or '')[:2200]
                user_prompt = (
                    f"Subject: {subject_title}\n"
                    f"Lesson: {lesson_title}\n"
                    f"Instruction: {action_instructions.get(action, action_instructions['ask_question'])}\n"
                    f"Preferred Language: {'Hindi (हिन्दी) + English Medical Terms' if language == 'hi' or action == 'explain_hi' else 'English'}\n"
                    f"Student Question / Topic: {q_clean or lesson_title}\n"
                    f"Lesson Reference Context:\n{ctx_excerpt}"
                )
                resp = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.5,
                    max_tokens=1300
                )
                return resp.choices[0].message.content, "openai_bpt"
            except Exception as e:
                print(f"OpenAI BPT call failed: {e}. Using BPT Knowledge Engine.")

        return cls._bpt_knowledge_fallback(
            q_clean, action, language, lesson_title, subject_title, lesson_context, definitions or []
        ), "bpt_knowledge_engine"

    @classmethod
    def _bpt_knowledge_fallback(cls, question, action, language, lesson_title, subject_title, lesson_context, definitions):
        topic = lesson_title or question or subject_title or "Physiotherapy Core Concept"
        q_low = f"{question} {lesson_title} {subject_title}".lower()

        # Strip HTML tags from lesson_context for clean excerpt
        import re
        plain_ctx = re.sub(r'<[^>]+>', ' ', lesson_context or '')
        plain_ctx = re.sub(r'\s+', ' ', plain_ctx).strip()
        excerpt = plain_ctx[:420] + ('...' if len(plain_ctx) > 420 else '')

        if action == 'translate_terms':
            rows = []
            for d in definitions[:6]:
                if isinstance(d, dict):
                    rows.append(f"| **{d.get('term', '')}** | {d.get('hindi_term', 'चिकित्सीय शब्द')} | {d.get('definition', '')} |")
            if not rows:
                for eng, hi, desc in cls.BPT_MEDICAL_GLOSSARY[:8]:
                    rows.append(f"| **{eng}** | {hi} | {desc} |")
            table = "\n".join(rows)
            return f"""### 🌐 Medical Terminology (English ↔ हिन्दी) — {topic}

| English Term | हिन्दी अर्थ (Hindi) | Clinical Meaning |
|---|---|---|
{table}

> **Tip:** BPT university exams (RGUHS/MUHS/KUHS) expect standard English anatomical/clinical terms alongside clear physiological reasoning. Use the Hindi meanings above to build deep conceptual clarity!"""

        if action == 'explain_hi' or language == 'hi':
            return f"""### 🩺 सरल हिन्दी व्याख्या (Hindi AI Mentor): {topic}

**विषय (Subject):** {subject_title or 'Bachelor of Physiotherapy (BPT)'}

#### 1. मुख्य अवधारणा (Core Concept in Simple Hindi)
**{topic}** फिजियोथेरेपी (BPT) का एक अत्यंत महत्वपूर्ण क्लिनिकल और आधारभूत विषय है। इसका मुख्य उद्देश्य मानव शरीर की संरचना (Anatomy), कार्यप्रणाली (Physiology) और बायोमैकेनिक्स को समझकर रोगी का सुरक्षित मूल्यांकन (Assessment) और पुनर्वास (Rehabilitation) करना है।

{f'> **Lesson Summary Reference:** {excerpt}' if excerpt else ''}

#### 2. परीक्षा और क्लिनिकल मुख्य बिंदु (Key Clinical Points)
- **शारीरिक आधार (Anatomical & Physiological Basis):** किसी भी जोड़ (Joint), मांसपेशी (Muscle) या तंत्रिका (Nerve) का मूल्यांकन करते समय उसकी सामान्य स्थिति (Normal Alignment) और गति की सीमा (ROM) को समझना आवश्यक है।
- **मूल्यांकन प्रक्रिया (Assessment Protocol):** रोगी की हिस्ट्री लेने के बाद Inspection (निरीक्षण), Palpation (स्पर्श परीक्षण), ROM (Goniometry), और MMT (0–5 ग्रेडिंग) की जाती है।
- **उपचार सिद्धांत (Physiotherapy Management):** दर्द कम करने के लिए Electrotherapy (जैसे TENS, IFT, Ultrasound) और शक्ति व गतिशीलता बढ़ाने के लिए Exercise Therapy (Stretching, Strengthening, Mobilization) का उपयोग किया जाता है।

#### 3. प्रमुख शब्दावली (English → हिन्दी)
- **Range of Motion (ROM):** जोड़ की गति की सीमा
- **Contraindication:** वह स्थिति जिसमें कोई विशेष थेरेपी नहीं दी जानी चाहिए (सावधानी)
- **Rehabilitation:** रोगी को पुनः सामान्य जीवन और कार्यक्षमता में लौटाना

⚠️ *शैक्षणिक नोट: यह जानकारी अध्ययन (BPT Education) के लिए है; वास्तविक रोगी उपचार योग्य क्लिनिकल सुपरविज़न में ही किया जाना चाहिए।*"""

        if action == 'summarize':
            return f"""### 📋 High-Yield Exam Revision Summary: {topic}

**Subject:** {subject_title or 'BPT Curriculum'}

1. **Core Definition & Scope:**
   {excerpt or f'{topic} integrates foundational medical science with hands-on physiotherapeutic assessment and clinical reasoning.'}
2. **Must-Remember Exam Points:**
   - Identify primary anatomical landmarks, axis/plane of motion, or physiological pathway.
   - Always check **Indications vs. Contraindications** before applying any therapeutic modality or manual technique.
   - Document objective baseline values (ROM in degrees, MMT 0–5 Oxford grade, VAS 0–10 pain score) using **SOAP** format.
3. **Viva / University Exam Tip:**
   - For **10-mark Long Answers**: Structure as *Definition → Classification/Mechanism → Assessment/Procedure → Indications & Contraindications → Clinical Physiotherapy Management*.
   - For **2-mark Short Notes**: State the exact definition + 1 clinical example."""

        if action == 'generate_mcq':
            if any(k in q_low for k in ['rom', 'goniomet', 'exercise', 'mmt', 'muscle']):
                return f"""### 🎯 BPT Exam Practice MCQs — {topic}

**Q1. Which Oxford Manual Muscle Testing (MMT) grade indicates full range of motion against gravity with NO added resistance?**
- A) Grade 2 (Poor)
- B) Grade 3 (Fair) *(Correct)*
- C) Grade 4 (Good)
- D) Grade 5 (Normal)
*Rationale:* Grade 3 represents ability to move through full available ROM against gravity alone.

**Q2. When measuring knee flexion with a universal goniometer, the stationary arm is aligned with the:**
- A) Lateral malleolus
- B) Greater trochanter of the femur *(Correct)*
- C) Tibial tuberosity
- D) Iliac crest
*Rationale:* Fulcrum at lateral epicondyle of femur, stationary arm toward greater trochanter, moving arm toward lateral malleolus.

**Q3. According to the Concave-Convex Rule, when a convex joint surface moves on a fixed concave surface, glide occurs in which direction relative to bone roll?**
- A) Same direction as roll
- B) Opposite direction to roll *(Correct)*
- C) Perpendicular to the axis
- D) Superiorly only
*Rationale:* Convex-on-concave arthrokinematics produce roll and glide in opposite directions."""
            if any(k in q_low for k in ['electro', 'tens', 'ultrasound', 'ift', 'diathermy']):
                return f"""### 🎯 BPT Exam Practice MCQs — {topic}

**Q1. Conventional (High-frequency) TENS primarily relieves acute pain by:**
- A) Thermal deep tissue heating
- B) Activating A-beta fibers via Pain Gate Control Theory *(Correct)*
- C) Motor end-plate denervation
- D) Protein denaturation
*Rationale:* Melzack & Wall's Pain Gate Theory: large-diameter A-beta afferents inhibit substantia gelatinosa pain transmission.

**Q2. Which of the following is an absolute contraindication for Short Wave Diathermy (SWD)?**
- A) Chronic osteoarthritis
- B) Cardiac pacemaker or metallic implants in the treatment field *(Correct)*
- C) Subacute muscle strain
- D) Mild joint stiffness
*Rationale:* Electromagnetic energy heats metal and disrupts pacemaker circuitry.

**Q3. Typical therapeutic ultrasound frequencies used in physiotherapy practice are:**
- A) 20 Hz – 50 Hz
- B) 1 MHz and 3 MHz *(Correct)*
- C) 27.12 MHz
- D) 2450 MHz
*Rationale:* 1 MHz penetrates deeper (3–5 cm); 3 MHz treats superficial tissues (1–2 cm)."""
            return f"""### 🎯 BPT Exam Practice MCQs — {topic}

**Q1. In the normal human gait cycle, the stance phase accounts for approximately what percentage of the total cycle?**
- A) 40%
- B) 50%
- C) 60% *(Correct)*
- D) 75%
*Rationale:* Normal gait consists of ~60% Stance Phase and ~40% Swing Phase.

**Q2. Which clinical sign is characteristic of an Upper Motor Neuron (UMN) lesion?**
- A) Flaccidity and fasciculations
- B) Velocity-dependent spasticity and hyperreflexia *(Correct)*
- C) Severe focal muscle wasting early on
- D) Absent Babinski sign
*Rationale:* UMN lesions remove descending inhibition, resulting in spasticity, hyperreflexia, clonus, and positive Babinski.

**Q3. Which component of the SOAP clinical note records Goniometry ROM and MMT grades?**
- A) Subjective (S)
- B) Objective (O) *(Correct)*
- C) Assessment (A)
- D) Plan (P)
*Rationale:* Objective data includes measurable clinical examination findings."""

        if action == 'examples':
            return f"""### 🏥 Clinical Case Examples — {topic}

**Case 1: Post-Immobilization Joint Stiffness**
- **Patient Profile:** 38-year-old post-fracture distal radius after 6 weeks cast removal.
- **Assessment Findings:** Wrist flexion ROM 25° (normal ~80°), grip strength reduced, pain VAS 5/10 at end-range.
- **Clinical Reasoning:** Apply gentle Grade I–II Maitland oscillations for pain relief, followed by Grade III–IV mobilization + active-assisted ROM exercises, monitored under qualified supervision.

**Case 2: Functional Muscle Weakness & Gait Deviation**
- **Patient Profile:** 55-year-old with gluteus medius weakness (MMT Grade 3-) presenting with Trendelenburg gait.
- **Assessment Findings:** Contralateral pelvic drop during single-leg stance phase.
- **Clinical Reasoning:** Progressive closed-chain hip abductor strengthening, balance/proprioceptive training, and gait re-education with mirror biofeedback."""

        # Default Q&A grounded in lesson
        return f"""### 🤖 SmartEdu BPT AI Mentor — {topic}

**Subject:** {subject_title or 'Bachelor of Physiotherapy'}  
**Your Question:** *"{question or lesson_title}"*

#### Clinical & Academic Explanation:
1. **Conceptual Overview:**
   {excerpt or f'In **{topic}**, understanding normal anatomy/physiology allows the physiotherapist to distinguish structural pathology from functional impairment.'}
2. **Clinical Assessment & Application:**
   - **Observe & Palpate:** Inspect posture, symmetry, swelling, or muscle wasting before active testing.
   - **Quantify Objectively:** Use standardized tools (Universal Goniometer for ROM, 0–5 Oxford Scale for MMT, VAS for pain).
   - **Evidence-Based Progression:** Always progress from pain-free passive/assisted motion → active control → functional resistance and task-specific training.
3. **Interactive Next Steps:**
   - Click **"Explain in Hindi"** above for a simple Hindi/Hinglish breakdown.
   - Click **"Medical Terms (EN→HI)"** to translate technical words.
   - Click **"Generate MCQs"** to practice university-style questions while watching the lecture!

*(Academic demonstration notice: clinical patient interventions always require qualified physiotherapy supervision.)*"""
