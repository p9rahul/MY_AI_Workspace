import json
import sqlite3

import numpy as np
from openai import OpenAI


DATABASE = "memory.db"


embedding_client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


def create_database():
    connection = sqlite3.connect(DATABASE)
    #
    cursor = connection.cursor()
    #Columns/fileds/attribute
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_message TEXT,
            assistant_message TEXT,
            embedding TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()#save in DB, once commit no roll back
    connection.close()


def create_embedding(text):
    response = embedding_client.embeddings.create(
        model="nomic-embed-text",
        input=text
    )
    
    return response.data[0].embedding


def cosine_similarity(vector1, vector2):
    v1 = np.array(vector1)
    v2 = np.array(vector2)

    return np.dot(v1, v2) / (
        np.linalg.norm(v1) *
        np.linalg.norm(v2)
    )

#Stores : user_message + assistant_message -> Embedding -> Sqlite
def save_memory(user_message, assistant_message):
    text = user_message + "\n" + assistant_message

    embedding = create_embedding(text)
    

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO memories
        (
            user_message,
            assistant_message,
            embedding
        )
        VALUES (?, ?, ?)
        """,
        (
            user_message,
            assistant_message,
            json.dumps(embedding) #embedding is number list and can not be inserted into DB so json takes this and convet into string & save into DB.
        )
    )

    connection.commit()
    connection.close()

#takes user_query, convert into embedding , compare with stored embedding, Find similarity , retrun relevant memories
def search_semantic_memories(
    query,
    top_k=3,
    threshold=0.50 #only when score is match then only value will consider
):
    query_embedding = create_embedding(query)

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            user_message,
            assistant_message,
            embedding,
            created_at
        FROM memories
    """)
    #it has all rows 
    rows = cursor.fetchall()

    connection.close()

    results = []

    for (user_message,assistant_message,embedding_json,created_at) in rows:
        memory_embedding = json.loads(embedding_json)

        score = cosine_similarity(query_embedding,memory_embedding)
        
        if score >= threshold:
            results.append({
                "user_message": user_message,
                "assistant_message": assistant_message,
                "created_at": created_at,
                "score": score
            })
    
    
    results.sort(
        key=lambda item: item["score"],
        reverse=True # this will return highest score 1st
    )

    #print(results)

    return results[:top_k]

def save_semantic_memory(fact):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    embedding = create_embedding(fact)

    cursor.execute(
        """
        INSERT INTO memories
        (
            user_message,
            assistant_message,
            embedding
        )
        VALUES (?, ?, ?)
        """,
        (
            fact,
            "",
            json.dumps(embedding)
        )
    )

    connection.commit()
    connection.close()