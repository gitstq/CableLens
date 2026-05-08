# Contributing to CableLens

Thank you for your interest in contributing to CableLens! This document provides guidelines for contributing.

## How to Contribute

### Reporting Bugs
1. Check if the bug has already been reported in [Issues](https://github.com/gitstq/CableLens/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Your OS, Python version, and cable/device info
   - Screenshots if applicable

### Suggesting Features
1. Open an issue with the `[Feature Request]` label
2. Describe the feature and its use case
3. Explain why it would be useful for other users

### Submitting Pull Requests
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Write your code with clear comments
4. Add tests for new functionality
5. Ensure all tests pass: `python -m pytest tests/ -v`
6. Commit with conventional commit messages:
   - `feat: add new feature`
   - `fix: resolve bug description`
   - `docs: update documentation`
   - `refactor: code restructuring`
   - `test: add/update tests`
7. Push and create a Pull Request

### Code Style
- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings to all public functions and classes
- Keep functions focused and small
- Write self-documenting code with clear variable names

### Development Setup
```bash
git clone https://github.com/gitstq/CableLens.git
cd CableLens
pip install -e ".[dev]"
python -m pytest tests/ -v
```

## License
By contributing, you agree that your contributions will be licensed under the MIT License.
