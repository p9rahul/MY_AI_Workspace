Earlier in the course, we built a basic RAG system.
The basic pipeline was:

Document
↓
Embeddings (Coverting docs into numerical vector format, So it can be compared with other documents or the query)
↓
Similarity Search (match user question in docuemtns)
↓
Relevant Information (Retrive matched documents)
↓
LLM (send Query and relevant document to LLM)
↓
Answer

#Chunking-

Here is the text from the slide:
Suppose a document contains information about Python, MCP, RAG, and AI Agents. It contains 20 Pages.
The user asks: Who created Python?

- We don't want to give the entire document – all 20 pages to the LLM.
- Instead, we want to find the small section containing: "Python was created by Guido van Rossum..."
- So we break the document into chunks, create an embedding for each chunk, and later retrieve only the relevant chunks.

Example-
Take a documents and break into multiple parts.

After chunking:
Chunk 1: Python is a programming language.
Chunk 2: Python was created by Guido van Rossum and first released in 1991.
Chunk 3: Python is widely used in AI and machine learning.
Chunk 4: Python has many libraries such as Numpy and Pandas.

User asks: "Who created Python?"

RAG can retrieve Chunk 2 rather than processing the whole document.

- One important problem
  We shouldn't split the document randomly.
  For example:
  Chunk 1:Python was created by Guido
  Chunk 2:van Rossum in 1991.
  We have separated the important information.
  We have "destroyed" an important piece of context

- There are different ways to create chunks.
  we will use a simple "fixed-size approach" based on words because it is easy to understand and implement.
  But we will add one important feature: overlap.
  Without overlap:
  Chunk 1: A B C D E
  Chunk 2: F G H I J
  With overlap:
  Chunk 1: A B C D E
  Chunk 2: D E F G H
  Chunk 3: G H I J K

chunking ways-
fixed-size approach
Paragraph basis

-Why overlap?

- Because information near a chunk boundary can appear in both chunks.
- This improves the chance that the retrieved chunk contains enough context.
- But overlap should not be "excessive".
- For example:
- chunk_size = 200
- overlap = 190
- would create "enormous" duplication.
- That increases storage, embedding work, and retrieval candidates.
- So overlap should be meaningful, not excessive.

Practical-
**147. Building a Document Chunking Strategy with Metadata**

1. Create chunker.py
   def create_chunks(
   text,
   source, #file location
   chunk_size=200,
   overlap=50
   ):
   words = text.split()
   chunks = [] //Store output empty list
   start = 0
   chunk_id= 0
   while start < len(words):
   end = start + chunk_size
   chunk_text= " ".join(
   words[start:end]
   )

chunks.append({
"text": chunk_text,
"source": source,
"chunk_id": chunk_id
})  
chunk_id+= 1
start += chunk_size-overlap
return chunks

- Here it will store list that contain dictonary and return list

[
{"text": "", "source": "", "chunk_id":0},
{"text": "", "source": "", "chunk_id":1}
]

So, Notice something new
Our chunk is nolonger just text it contains text and metadata(file source location, chunk_id)

"Metadata"
Suppose we have four documents : python.txt , mcp.txt , rag.txt, agents.txt.
If our retriever returns some text, we also want to know:

- where did it come from? which document?
- which chunk?

So our record becomes:
Chunk
├── text
├── source
└── chunk_id
This information is called metadata.

**148. Generating Embeddings for Document Chunks**

Now we convert each chunk into a vector.
Our pipeline is:
Chunk
↓
Ollama Embedding Model
↓
Vector
We will continue using the local Ollama setup from our earlier RAG work.

- Create:
  day12/embeddings.py

```python
from openai import OpenAI
client = OpenAI(
base_url="http://localhost:11434/v1",
api_key="ollama"
)
MODEL = "nomic-embed-text"
def create_embedding(text):
response = client.embeddings.create(
model=MODEL,
input=text
)
return response.data[0].embedding

def embed_chunks(chunks):
embedded_chunks= []
for chunk in chunks:
embedding = create_embedding(
chunk["text"]
)
embedded_chunks.append({
"text": chunk["text"],
"source": chunk["source"],
"chunk_id": chunk["chunk_id"],
"embedding": embedding //this is newly added, above it was not there
})
return embedded_chunks
```

- Now every chunk contains:
  •Text
  •Metadata(source, chunk_id)
  •Vector

**149. Building Semantic Search for Intelligent Retrieval**

**150. Building Hybrid Search: Combining Keyword and Semantic Retrieval**

**151. Understanding Re-Ranking: Finding the Most Relevant Results**

**152. Building a Vector Store with FAISS and ChromaDB**

**153. Building Semantic Search with ChromaDB**

**154. Evaluating and Improving RAG Retrieval Quality**

**155. Building the Complete Advanced RAG Retrieval Pipeline**

**156. Building the Final Answer Generator for Advanced RAG**

**157. Building the Final Runner for Our Advanced RAG Application**

**158. Practical Demo: Run and Test the Complete Advanced RAG Application**

**159. Building Retrieval Intelligence with Advanced RAG**
