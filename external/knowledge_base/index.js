import {
    Context,
    GeminiEmbedding,
    MilvusVectorDatabase,
} from '@zilliz/claude-context-core';

import { config } from 'dotenv';

config()

console.log("ENV", process.env.MILVUS_ADDRESS)

const RESILIENTDB_ROOT_DIR = '/home/ubuntu/incubator-resilientdb'

const embedding = new GeminiEmbedding({
    apiKey: process.env.GEMINI_API_KEY,
    model: process.env.EMBEDDING_MODEL
});

const vectorDatabase = new MilvusVectorDatabase({
    address: process.env.MILVUS_ADDRESS,
    token: process.env.MILVUS_TOKEN
});

const context = new Context({
    embedding,
    vectorDatabase
});

// We have already indexed this
// const stats = await context.indexCodebase(RESILIENTDB_ROOT_DIR, (progress) => {
//     console.log(`${progress.phase} - ${progress.percentage}%`);
// });

// console.log(`Indexed ${stats.indexedFiles} files with ${stats.totalChunks} chunks`);

const results = await context.semanticSearch(
    RESILIENTDB_ROOT_DIR,
    'How does view change work?',
    50,
    0.3
);

results.forEach(result => {
    console.log(`${result.relativePath}:${result.startLine}-${result.endLine}`);
    console.log(`Score: ${result.score}`);
    console.log(result.content);
});