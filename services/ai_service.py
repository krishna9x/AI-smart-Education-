import os
import json
from flask import current_app
from openai import OpenAI

SYSTEM_PROMPT = """You are SmartEdu AI, an advanced, highly knowledgeable, and friendly AI Study Assistant integrated into the Smart Education Learning Management System (LMS).
You specialize in Computer Science & Engineering, Information Technology, Mathematics, Science, and general academic learning.

Key Guidelines:
1. Explain concepts step-by-step with clear examples, diagrams (ASCII/Markdown), and code snippets where applicable.
2. Support both English and Hindi/Hinglish as requested by the student.
3. For programming doubts (Python, Java, C, C++, HTML, CSS, JavaScript, SQL), provide clean, well-commented code, explain time/space complexity, and highlight potential pitfalls.
4. For mathematical queries, show detailed step-by-step derivations.
5. If reference documents or PDF context chunks are provided, ALWAYS cite the page numbers accurately (e.g., "[Ref: Page 2]").
6. Keep your tone encouraging, professional, and pedagogically sound.
"""

class AIService:
    @staticmethod
    def get_client():
        api_key = current_app.config.get('OPENAI_API_KEY') or os.environ.get('OPENAI_API_KEY')
        if api_key and api_key.strip() and not api_key.startswith('your-'):
            try:
                return OpenAI(api_key=api_key)
            except Exception as e:
                print(f"Error initializing OpenAI client: {e}")
                return None
        return None

    @classmethod
    def generate_chat_response(cls, conversation_history, context_chunks=None, student_level="Undergraduate"):
        client = cls.get_client()
        model_name = current_app.config.get('OPENAI_MODEL', 'gpt-4o-mini')
        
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

        # Build message payload
        messages_payload = [{"role": "system", "content": system_content}]
        for msg in conversation_history:
            messages_payload.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })

        # Call OpenAI if client exists
        if client:
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=messages_payload,
                    temperature=0.7,
                    max_tokens=1500
                )
                reply = response.choices[0].message.content
                return reply, list(set(citations)), "openai"
            except Exception as e:
                print(f"OpenAI API call failed: {e}. Falling back to SmartEdu Knowledge Engine.")
                fallback_reply = cls._intelligent_fallback_response(conversation_history[-1].get('content', ''), context_chunks)
                return fallback_reply, list(set(citations)), "fallback"
        else:
            # Fallback engine when OpenAI key is not provided yet
            last_user_query = conversation_history[-1].get('content', '') if conversation_history else ''
            fallback_reply = cls._intelligent_fallback_response(last_user_query, context_chunks)
            return fallback_reply, list(set(citations)), "knowledge_engine"

    @classmethod
    def _intelligent_fallback_response(cls, query, context_chunks=None):
        q_lower = query.lower().strip()
        
        # If RAG context chunks are provided, answer grounded in the document
        if context_chunks:
            p_nums = list(set(str(c.get('page', 1)) for c in context_chunks))
            pages_str = ", ".join(f"Page {p}" for p in p_nums)
            
            excerpt = context_chunks[0].get('text', '')[:400]
            return f"""### 📄 Document-Grounded Answer ({pages_str})

Based on the study material you uploaded, here is the relevant explanation for your query: **"{query}"**:

> *"{excerpt}..."*

#### Key Takeaways from Document:
1. **Core Concept:** The document discusses this subject in detail across {pages_str}.
2. **Context Summary:** The excerpts identify fundamental principles, definitions, and operational mechanisms relevant to your query.
3. **Study Recommendation:** Review the detailed examples and practice questions on these pages for complete exam preparation.

*(References: {pages_str})*
"""

        # DSA: Binary Tree / Graph / Sorting / Searching
        if any(w in q_lower for w in ['binary search tree', 'bst', 'binary tree']):
            return """### 🌲 Binary Search Tree (BST) Explained

A **Binary Search Tree (BST)** is a node-based binary tree data structure with the following properties:
- The **left subtree** of a node contains only nodes with keys **less than** the node’s key.
- The **right subtree** of a node contains only nodes with keys **greater than** the node’s key.
- Both the left and right subtrees must also be binary search trees.

#### ⏱️ Time Complexity:
| Operation | Average Case | Worst Case (Skewed) |
|---|---|---|
| Search | $O(\\log n)$ | $O(n)$ |
| Insertion | $O(\\log n)$ | $O(n)$ |
| Deletion | $O(\\log n)$ | $O(n)$ |

#### 💻 Python Implementation:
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
```

**Tip:** Inorder traversal of a BST always yields keys in sorted ascending order!"""

        # Operating Systems: Deadlock / Paging / CPU Scheduling
        if any(w in q_lower for w in ['deadlock', 'operating system', 'semaphore', 'banker']):
            return """### ⚙️ Operating Systems: Deadlock & Prevention

A **Deadlock** occurs when a set of processes are blocked because each process is holding a resource and waiting for another resource acquired by some other process.

#### 4 Necessary Coffman Conditions for Deadlock:
1. **Mutual Exclusion:** At least one resource must be held in a non-shareable mode.
2. **Hold and Wait:** A process must be holding at least one resource and waiting to acquire additional resources.
3. **No Preemption:** Resources cannot be preempted; they are released only voluntarily.
4. **Circular Wait:** A closed chain of processes exists such that each process holds at least one resource needed by the next.

#### 🛡️ Banker's Algorithm (Deadlock Avoidance):
The Banker’s algorithm tests for safety by simulating the allocation of predetermined maximum possible amounts of all resources, before deciding whether allocation should be allowed to continue.

$$Need[i][j] = Max[i][j] - Allocation[i][j]$$"""

        # DBMS: Normalization / ACID
        if any(w in q_lower for w in ['normalization', 'acid', 'dbms', 'sql', 'foreign key']):
            return """### 🗄️ Database Management Systems: Normalization

**Normalization** is the systematic approach of decomposing tables to eliminate data redundancy (repetition) and undesirable characteristics like Insertion, Update, and Deletion Anomalies.

#### Normal Forms Overview:
1. **1NF (First Normal Form):**
   - Each column must contain atomic (indivisible) values.
   - No repeating groups or arrays.
2. **2NF (Second Normal Form):**
   - Must be in 1NF.
   - **No Partial Dependency:** All non-prime attributes must be fully functionally dependent on the entire Primary Key.
3. **3NF (Third Normal Form):**
   - Must be in 2NF.
   - **No Transitive Dependency:** Non-prime attributes must not depend on other non-prime attributes ($X \\to Y$).
4. **BCNF (Boyce-Codd Normal Form):**
   - Strictly for every functional dependency $X \\to Y$, $X$ must be a **Super Key**."""

        # Notes Generation request
        if 'notes' in q_lower or 'summary' in q_lower:
            return f"""### 📝 Comprehensive Study Notes: {query.title()}

#### 1. Overview & Definition
The subject of **{query}** is a core pillar of modern computer science and engineering curricula. It addresses how computational resources, algorithmic structures, and system architectures interact efficiently.

#### 2. Key Architectural Components
- **Modular Design:** Separation of concerns allows scalability and reusability.
- **Efficiency Metrics:** Evaluated primarily on Time Complexity $O(f(n))$ and Space Complexity $O(g(n))$.
- **Robust Error Handling:** Ensuring fail-safe behavior under edge conditions.

#### 3. Real-World Applications
- Cloud-native computing and microservices.
- High-throughput transaction systems.
- Embedded devices and distributed networks.

#### 4. Viva & Examination Questions:
1. *What is the primary difference between theoretical complexity and empirical runtime?*
2. *How do memory constraints affect this architecture?*"""

        # MCQ Quiz Generation request
        if 'mcq' in q_lower or 'quiz' in q_lower:
            return f"""### 🎯 Quick Interactive Quiz on {query.title()}

**Q1. What is the time complexity of searching an element in a balanced Binary Search Tree?**
- A) $O(1)$
- B) $O(\\log n)$ *(Correct)*
- C) $O(n)$
- D) $O(n \\log n)$
*Explanation:* In a balanced BST, each comparison reduces the search space by half, giving logarithmic time.

---

**Q2. Which of the following conditions is NOT required for a deadlock to occur?**
- A) Mutual Exclusion
- B) Circular Wait
- C) Process Preemption *(Correct)*
- D) Hold and Wait
*Explanation:* Deadlocks require **No Preemption**; allowing preemption prevents deadlocks.

---

**Q3. Which normal form addresses transitive dependencies?**
- A) 1NF
- B) 2NF
- C) 3NF *(Correct)*
- D) BCNF
*Explanation:* 3NF eliminates transitive dependencies between non-key attributes."""

        # General / Friendly fallback
        return f"""### 🎓 SmartEdu Study Assistant

Hello! I have analyzed your question: **"{query}"**.

#### Detailed Solution:
1. **Fundamental Principle:** In computer science and academic studies, mastering this concept requires breaking the problem into modular, testable sub-components.
2. **Implementation Strategy:**
   - Define your base case and constraints clearly.
   - Select optimal data structures to minimize algorithmic complexity.
   - Validate with representative test vectors and edge cases.
3. **Practice Suggestion:**
   - Review related lecture videos in the **Courses** module.
   - Practice hands-on problems in the **Online Examinations** section.
   - You can also upload your course PDF in the **Document Assistant** tab to get page-by-page grounded answers!

*Feel free to ask for code implementations, Hindi explanation, step-by-step derivations, or flashcards!*"""
