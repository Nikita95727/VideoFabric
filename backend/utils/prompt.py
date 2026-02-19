"""
Prompt Optimization Utilities
Helper functions to clean and optimize text prompts for AI generation.
"""
import ssl
import os

# Fix SSL certificate issues for NLTK downloads
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

# NLTK imports with fallback
NLTK_AVAILABLE = False
try:
    import nltk
    from nltk.tokenize import word_tokenize
    from nltk.corpus import stopwords
    from nltk.tag import pos_tag
    
    # Download required resources
    nltk_data_dir = os.path.expanduser("~/nltk_data")
    os.makedirs(nltk_data_dir, exist_ok=True)
    
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        nltk.download('punkt', quiet=True)
    
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)
    
    try:
        nltk.data.find('taggers/averaged_perceptron_tagger')
    except LookupError:
        nltk.download('averaged_perceptron_tagger', quiet=True)
    
    # Verify resources are available
    stopwords.words('english')
    NLTK_AVAILABLE = True
except Exception as e:
    print(f"NLTK not available, using fallback: {e}")
    NLTK_AVAILABLE = False

# CLIP tokenizer with fallback
tokenizer = None
try:
    from transformers import CLIPTokenizer
    tokenizer = CLIPTokenizer.from_pretrained("openai/clip-vit-large-patch14")
except Exception as e:
    print(f"CLIP tokenizer not available, using word count fallback: {e}")
    tokenizer = None


def count_tokens(prompt: str) -> int:
    """Count tokens using CLIP tokenizer or fallback to word estimate."""
    if not prompt:
        return 0
    
    if tokenizer:
        return len(tokenizer.encode(prompt))
    
    # Fallback: ~4 characters per token estimate
    return max(1, len(prompt) // 4)


def optimize_prompt(prompt: str) -> str:
    """
    Optimize prompt by removing non-essential words while preserving meaning.
    Target: Reduce token count for better adherence to limits (77 tokens).
    
    If NLTK is not available, uses a simple fallback strategy.
    """
    if not prompt:
        return ""
    
    if not NLTK_AVAILABLE:
        # Fallback: simple optimization without NLP
        return _simple_optimize(prompt)
    
    try:
        return _nltk_optimize(prompt)
    except Exception as e:
        print(f"NLTK optimization failed, using fallback: {e}")
        return _simple_optimize(prompt)


def _simple_optimize(prompt: str) -> str:
    """Simple optimization without NLTK - removes common stopwords."""
    # Common English stopwords to remove
    simple_stopwords = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'that', 'which', 'who', 'whom', 'this', 'these', 'those', 'it',
        'its', 'very', 'just', 'also', 'only', 'even', 'more', 'most',
        'other', 'some', 'any', 'each', 'every', 'both', 'few', 'all',
        'being', 'into', 'through', 'during', 'before', 'after', 'above',
        'between', 'under', 'again', 'further', 'then', 'once', 'here',
        'there', 'when', 'where', 'why', 'how', 'what', 'so', 'than'
    }
    
    # Keep critical words
    critical = {'no', 'not', 'nor', 'never', 'without', 'none'}
    
    words = prompt.split()
    optimized = []
    
    for word in words:
        word_lower = word.lower().strip('.,!?;:')
        
        # Keep if not a stopword or is critical
        if word_lower not in simple_stopwords or word_lower in critical:
            optimized.append(word)
    
    result = " ".join(optimized)
    
    # Clean up punctuation spacing
    result = result.replace(" ,", ",").replace(" .", ".").replace(" !", "!")
    
    return result


def _nltk_optimize(prompt: str) -> str:
    """Full NLTK-based optimization with POS tagging."""
    from nltk.tokenize import word_tokenize
    from nltk.corpus import stopwords
    from nltk.tag import pos_tag
    
    # tokenize
    words = word_tokenize(prompt)
    
    # tagging
    tagged = pos_tag(words)
    
    # Filter
    stop_words = set(stopwords.words('english'))
    # Critical words to keep even if in stopwords
    critical = {'no', 'not', 'nor', 'over', 'under', 'above', 'below', 'up', 'down'}
    stop_words = stop_words - critical
    
    optimized = []
    
    for word, tag in tagged:
        word_lower = word.lower()
        
        # Keep if:
        # 1. Not a stopword OR is critical
        # 2. Is Noun (NN*), Verb (VB*), Adjective (JJ*), Adverb (RB*)
        # 3. Is negation
        # 4. Is punctuation (keep commas/periods for structure)
        
        if word_lower in stop_words and word_lower not in critical:
            continue
            
        if tag.startswith(('NN', 'VB', 'JJ', 'RB')) or word_lower in critical or not word.isalpha():
            optimized.append(word)
    
    # Reconstruct
    result = " ".join(optimized)
    
    # Clean up punctuation spacing
    result = result.replace(" ,", ",").replace(" .", ".").replace(" !", "!")
    
    return result

