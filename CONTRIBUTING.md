# Contributing to AI Research Agent

Thank you for your interest in contributing! Here's how you can help improve this project.

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](https://github.com/Alyssa-286/Research-agent/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Python version and OS
   - Error messages/traceback

### Suggesting Enhancements

1. Check existing [Issues](https://github.com/Alyssa-286/Research-agent/issues) for similar suggestions
2. Create a new issue describing:
   - The enhancement idea
   - Why it would be useful
   - Potential implementation approach

### Submitting Pull Requests

1. Fork the repository
2. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. Make your changes with clear commit messages:
   ```bash
   git commit -m "Add: brief description of changes"
   ```
4. Push to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```
5. Open a Pull Request with:
   - Clear description of changes
   - Reference to related issues
   - Any new dependencies added

### Coding Standards

- Follow PEP 8 style guide
- Add docstrings to functions and classes
- Write meaningful commit messages
- Add type hints where applicable

### Testing

Before submitting a PR:

1. Test your changes locally
2. Ensure all existing functionality still works
3. Add comments for complex logic

## Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/Research-agent.git
cd Research-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or .\venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file with your API keys
cp .env.example .env
# Edit .env with your credentials
```

## Project Structure

- `main.py` - Agent initialization and orchestration
- `tools.py` - Tool definitions (search, wiki, save)
- `requirements.txt` - Python dependencies
- `README.md` - User documentation
- `LICENSE` - MIT License

## Questions?

Feel free to open an issue or discussion for questions about contributing.

Thank you for making AI Research Agent better! 🚀
