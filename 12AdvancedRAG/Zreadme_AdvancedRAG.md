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
Suppose the user asks:
"What Python libraries are commonly used?"
✓ We embed the question.
Then compare the question vector with our document vectors

Conceptually:
User Question
↓
Embedding
↓
Vector
↓
Compare with document vectors
↓
Similarity
↓
Top results (lie top 3 docks)

Create:
day12/retriever.py

```python
import numpyas np
from embeddings import create_embedding

#create the similarity between 2 documents and returns score between 0,1
def cosine_similarity(vector1,vector2):
v1 = np.array(vector1)
v2 = np.array(vector2)
return np.dot(v1, v2) / (
np.linalg.norm(v1)

- np.linalg.norm(v2)
  )

#This function takes query/question , chunks, top 5 chunks which is matching with query
def semantic_search(
query,
chunks,
top_k=5
):
query_embedding= create_embedding(query)
results = []
for chunk in chunks:
score = cosine_similarity(query_embedding,chunk["embedding"])
results.append({
"text": chunk["text"],
"source": chunk["source"],
"chunk_id": chunk["chunk_id"],
"semantic_score": score
})

#now,sort on basis of semantic_score in decending order
results.sort(
key=lambda item:
item["semantic_score"],
reverse=True
)
return results[:top_k] #Top 5 chunks will be retrive
```

- Semantic search is very good at understanding meaning. it's not keyword search
  For example:
  "What protocol allows AI applications to communicate with tools?“
  might retrieve information about:
  "Model Context Protocol.“
  Even though the exact words may be different.
  But there is another type of query:
  "What does generate_password do?"
  Here, exact keyword matching can be extremely useful.

Semantic Search Good for:
•meaning
•concepts
•paraphrasing
•natural language

Keyword Search Good for:
•exact terms
•identifiers
•names
•rare technical words

**150. Building Hybrid Search: Combining Keyword and Semantic Retrieval**

Hybrid Search
The idea is simple:

        Query

┌────────┴────────┐
Keyword Search Semantic Search
↓ --------------------- ↓
Keyword Score Semantic Score
└────────┬────────┘
Combined Score
↓
Top Results

###Add this to retriever.py:

```python

#Now create the Keyword search:
def keyword_score(query,text):
query_words= set(query.lower().split())
text_words= set(text.lower().split())

if not query_words:
return 0.0
matches = (
query_words
&
text_words
)
return len(matches) / len(query_words)


#Now create the hybrid search: top_k documents
def hybrid_search(query,chunks,top_k=5,semantic_weight=0.7,keyword_weight=0.3):
query_embedding= create_embedding(query)
results = []

for chunk in chunks:
semantic = cosine_similarity(query_embedding,chunk["embedding"])
keyword = keyword_score(query,chunk["text"])

combined = (semantic * semantic_weight + keyword * keyword_weight)
results.append({
"text": chunk["text"],
"source": chunk["source"],
"chunk_id": chunk["chunk_id"],
"semantic_score": semantic,
"keyword_score": keyword,
"combined_score": combined
})

results.sort(
key=lambda item:
item["combined_score"],
reverse=True
)
return results[:top_k]

```

The important formula is:
Combined Score = 0.7 ×Semantic Score - 0.3 ×Keyword Score
These weights are simply starting values.

**151. Understanding Re-Ranking: Finding the Most Relevant Results**

Now we have another problem.
Suppose hybrid search returns five candidates.
They may be reasonably relevant, but not perfectly ranked.
For example:
Rank1→ Python is a programming language.
Rank2→ Python has many libraries.
Rank3→ Python uses indentation.
Rank4→ NumPy and Pandas are Python libraries.
The fourth result may actually be the best answer.

So we introduce a second stage: This is called re-ranking.
Query
↓
Hybrid Search
↓
Candidate Results
↓
Re-ranker
↓
Best Results
↓
LLM

The key idea is:
Retrieval finds candidates.
Re-ranking decides which candidates are most relevant.
For teaching,we will use our local Ollama model.

- Reanking will done by LLM

Create:
day12_rag/reranker.py

```python

from openai import OpenAI
client = OpenAI(
base_url="http://localhost:11434/v1",
api_key="ollama"
)
MODEL = ""qwen3:1.7b""

def rerank(query,candidates,top_k=3):
scored = []

#Given model LLM Role - document evaluator
for candidate in candidates:
prompt = f"""
You are a document relevance evaluator.
User Query:
{query}
Document:
{candidate["text"]}
Give a relevance score from 0 to 100.
100 = directly answers the query
0 = completely irrelevant
Return ONLY the number.
"""

# Now, send this prompt to model
response = client.chat.completions.create(
model=MODEL,
messages=[
{
"role": "user",
"content": prompt
}
],
temperature=0
)

score_text= (response.choices[0].message.content.strip())
try:
score = float(score_text)
except ValueError:
score = 0

#**candidate - all documents will come
scored.append({**candidate,"rerank_score": score})
scored.sort(
key=lambda item:
item["rerank_score"],
reverse=True
)
return scored[:top_k]

```

If we have 10 candidates,this makes 10 LLMcalls.
This is not good and "disadvantage" - That is slow and expensive compared with a dedicated re-ranking model.
We are using the LLM here to understand the architecture.
Production systems normally use more efficient dedicated re-rankers.

**152. Building a Vector Store with FAISS and ChromaDB**
Our manual search does:
Query
↓
Compare with every vector
↓
Sort
↓
Top-K

•With 100,000 vectors, doing everything manually is inefficient.
•FAISS(framework) provides a specialized vector-search index.

Conceptually:
Documents
↓
Embeddings
↓
FAISS Index
↓
Fast Vector Search

One important point:
FAISS does not replace embeddings.
It is the search/indexing layer.

FAISS primarily gives us vector indexing/search.
ChromaDB gives us a more complete developer-oriented abstraction for:
•documents
•embeddings
•metadata
•collections
•persistence
•vector search

Install:
pip install chromadb

We already have chunks and their embeddings:
Document
↓
Chunking
↓
Chunks
↓
Embeddings

Now we need some where to store those chunks,embeddings,and metadata so that we can search them later.
That is the job of ChromaDB.

Create: day12_rag/chroma_store.py

```python
import chromadb
#This loads the ChromaDBlibrary so that our Python program can use it.
client = chromadb.PersistentClient(
path="./chroma_db"
)
#We are creating a ChromaDB client.The word Persistent means: Store the database on disk so that it remains available even after the program stops.

collection = (client.get_or_create_collection(name="documents"))
### A collection is like a logical container inside ChromaDB.
# You can think of it roughly like a table in a traditional database.
# For our application,we create a collection called:documents
# get_or_create_collection:If the collection already exists,use it. If it doesn't exist, create it.
###

def add_chunks(chunks):
### Remember, our chunks already look something like:
{ "text": "Python was created by Guido van Rossum...",
"source": "python.txt",
"chunk_id": 0,
"embedding": [...]}
So this function's job is: Take these chunks and store them in ChromaDB.
###

documents = []
embeddings = []
ids = []
metadatas= []

### Why four lists?
Because each chunk has four important pieces of information:
Document text: "Python was created by..”
Embedding: [0.12, -0.45, 0.78, ...]
ID : python.txt_0
Metadata: source = python.txt
###

for chunk in chunks:
documents.append(
chunk["text"]
)
# This extracts: chunk["text"] and puts it into the documents list.For example, after it runs we get:
documents = [ "Python was created by Guido van Rossum...", "Python is widely used in AI...", "Python has many libraries..."]

embeddings.append(
chunk["embedding"]
)
ids.append(
f'{chunk["source"]}_'
f'{chunk["chunk_id"]}'
)
#Why do we need an ID?
BecauseChromaDBneedstodistinguishonestoredrecordfromanother.
ThinkofitlikeanIDnumberinadatabase.

metadatas.append({
"source": chunk["source"],
"chunk_id": chunk["chunk_id"]
})

collection.upsert(
ids=ids,
documents=documents,
embeddings=embeddings,
metadatas=metadatas
)
```

#upsert basically means:Insert these records,or update them if the same IDs already exist.

Next: We will add few more functions in Chroma_store.py,till now we have save our chunks in to CromaDB.

**153. Building Semantic Search with ChromaDB**

def search(
query_embedding,
top_k=5
):

•This function is used when the user asks aquestion.
•Suppose the user asks:"Who created Python?“
•First, we convert that question into an embedding:query_embedding
•That embedding is passed to:search function

return collection.query(
query_embeddings=[
query_embedding
],
n_results=top_k
)

This asks ChromaDB:Find the chunks whose embeddings are most similar to this query embedding.
And: top_k=5 means:
Give me the top 5 results.

Now ChromaDB maintains:
ID
├──Document
├──Embedding
└──Metadata
And because we use Persistent Client,the database survives application restarts.

When we search:
User Question
↓
Create Query Embedding
↓
ChromaDB
↓
Compare with stored embeddings
↓
Find most relevant chunks
↓
Return top 5

ChromaDB does not create the embeddings in this code.
Our earlier embeddings.py does that:
Text->EmbeddingModel->Vector

Then chroma_store.py takes that vector and stores it along with thedocumentandmetadata:

chroma_store.py is responsible for storing our document chunks,their embeddings and metadata in ChromaDB,and later retrieving them ost relevant chunks for a user's query.

**154. Evaluating and Improving RAG Retrieval Quality**

# **RAG Retrieval Evaluation**

Suppose our collection contains **5 files**, and we could search only within **1 file**.

## **Retrieval Quality**

Now one important concept.

Generating embeddings does not automatically mean that retrieval is good.

Retrieval quality depends on several things:

1. Chunk Size
2. Overlap
3. Embedding Model
4. Query Quality
5. Search Method
6. Ranking

### **Experiment Examples**

| Experiment   | Chunk Size | Overlap |
| ------------ | ---------- | ------- |
| Experiment 1 | 100        | 20      |
| Experiment 2 | 200        | 50      |
| Experiment 3 | 300        | 50      |

Then measure retrieval quality.

**Don't say:**

"200 words is always the best."

**Instead say:**

"200 words worked better for this dataset."

## **RAG Evaluation**

We should not evaluate RAG only by looking at the final answer.

Suppose the correct chunk is:- Chunk 4

And retrieval returns:

- Chunk 1
- Chunk 2
- Chunk 4

**Retrieval succeeded.**

We can make a very simple evaluation function.

### Create:day12_rag/evaluation.py

- For this demonstration, we manually identify the expected chunk because we already know which chunk contains the answer.
- In production systems also, large evaluation datasets are created in advance and used to measure retrieval quality.

### **Important Principle**

Build → Measure → Improve → Measure Again

## **Final RAG Architecture**

```
            DOCUMENT
                ↓
            CHUNKING
                ↓
            OVERLAP + METADATA
                ↓
            EMBEDDING
                ↓
            CHROMADB
                ↓
             VECTOR SEARCH
                  |
           ┌──────┴──────┐
           |             |
     SEMANTIC SEARCH  KEYWORD SEARCH
           |             |
           └──────┬──────┘
                  |
            HYBRID SEARCH
                  ↓
              CANDIDATES
                  ↓
              RE-RANKER
                  ↓
              TOP RESULTS
                  ↓
          LLM → FINAL ANSWER
```

**155. Building the Complete Advanced RAG Retrieval Pipeline**

advanced_rag.py

combined all code here

**156. Building the Final Answer Generator for Advanced RAG**
Generator.py

**157. Building the Final Runner for Our Advanced RAG Application**
Final Runner - main_runner.py

**158. Practical Demo: Run and Test the Complete Advanced RAG Application**

1. Install - pip install chromadb
2. sample file make it large , so it will create many chunks -200/chunk
3. Run $python main.py

- test - prompt question
  Q)who developed python and when was it 1st released?
  Q) what is **init** method use in python?
  Q) What is difference between pytorch & TensorFlow?

You : who developed python and when was it 1st released?

Retrieved Sources Candidates:

- python.txt (chunk 0)
- python.txt (chunk 13)
- python.txt (chunk 1)
- python.txt (chunk 14)
- python.txt (chunk 2)

Retrieved Sources Ranking:

- python.txt (chunk 0)
- python.txt (chunk 13)
- python.txt (chunk 1)

RAG :
Python was developed by Guido van Rossum and first released in 1991.

# **Advanced RAG Demonstration-Execution flow**

## **Architecture Flow**

```
User Query (main.py)
        |
        ↓
Query Embedding (embeddings.py)
        |
        ↓
ChromaDB (chroma_store.py)
        |
        ↓
Semantic Candidates (advanced_rag.py + chroma_store.py)
        |
        ├──────────────────────┐
        ↓                      ↓
 Semantic Score          Keyword Score
(advanced_rag.py)        (retriever.py)
        └──────────┬───────────┘
                   ↓
       Hybrid Ranking (advanced_rag.py)
                   |
                   ↓
       Candidates (advanced_rag.py)
                   |
                   ↓
          Re-ranker (reranker.py)
                   |
                   ↓
       Top Context (reranker.py)
                   |
                   ↓
    Returned to advanced_rag.py
                   |
                   ↓
        Ollama (generator.py)
                   |
                   ↓
 Final Answer (generator.py → main.py)
```

**159. Building Retrieval Intelligence with Advanced RAG**

## **Important Rule: Embedding Model Compatibility**

There is one rule I want you to remember.

If we embed documents using:

\- Model A

And queries using:

\- Model B

The vectors may not be compatible.

**So, the same embedding models should be used for both.**

## ** Advanced RAG Summary**

Today we upgraded Basic RAG into Advanced RAG.

- We learned that retrieval quality starts with good "chunking".
- We added overlap to "preserve" context.
- We added "metadata" so that retrieved information knows where it came from.
- We used "embeddings" for semantic search.
- We then discovered that "semantic search" alone is not always enough.
- Keyword search is excellent for exact technical terms and identifiers.
- So we combined keyword and semantic search into "hybrid search".
- Then we introduced "re-ranking".
- The retriever finds "candidates".
- The re-ranker determines which candidates are most relevant.
- We also looked at "FAISS" as a vector indexing technology and then used ChromaDB as the vector-store layer in our final application.
- Finally, we connected everything to an LLM.

## **Learning Journey**

- **Day 9:** Gave us an Autonomous Agent.
- **Day 10:** Gave us Advanced Planning.
- **Day 11:** Gave us Memory.
- **Day 12:** Has now given our systems Retrieval Intelligence.

## **What's Next?**

- **Day 13:** We will go deeper into MCP and move beyond the single MCP server we built earlier.
