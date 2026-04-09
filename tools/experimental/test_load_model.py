from sentence_transformers import SentenceTransformer
print('attempting to load model')
try:
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    print('model loaded OK')
    v = model.encode(['hello','hola'])
    print('encoded shape', len(v))
except Exception as e:
    print('ERROR loading model:', repr(e))
