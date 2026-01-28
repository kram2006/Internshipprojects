import os

# Project structure
structure = {
    'data_collection': ['__init__.py', 'wikipedia_fetcher.py', 'data_processor.py'],
    'rag': ['__init__.py', 'qdrant_client.py', 'embeddings.py', 'hybrid_search.py', 'rag_pipeline.py'],
    'cache': ['__init__.py', 'redis_cache.py', 'semantic_cache.py'],
    'agents': ['__init__.py', 'travel_agent.py'],
    'monitoring': ['__init__.py', 'prometheus_metrics.py', 'langfuse_tracing.py'],
    'documents': [],
    'scripts': ['collect_data.py'],
    '': ['main.py', 'config.py', 'models.py', 'test_api.py', '.env', 'requirements.txt', 'output.txt']
}

# Create structure
for folder, files in structure.items():
    if folder:
        os.makedirs(folder, exist_ok=True)
    for file in files:
        filepath = os.path.join(folder, file) if folder else file
        open(filepath, 'a').close()
        print(f"Created: {filepath}")

print("\n✅ Project structure created successfully!")
