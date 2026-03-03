# Contributing to UNI

Thank you for your interest in contributing to UNI! This document provides guidelines and instructions for contributing.

## 🚀 Quick Start

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/uni.git`
3. Create a branch: `git checkout -b feature/my-feature`
4. Make your changes
5. Run tests: `pytest`
6. Commit: `git commit -m "feat: add new feature"`
7. Push: `git push origin feature/my-feature`
8. Open a Pull Request

## 📋 Contribution Guidelines

### Code Style

- Follow PEP 8 for Python code
- Use type hints for function parameters and return values
- Write docstrings for all public functions
- Keep functions under 50 lines when possible
- Maximum nesting depth: 3 levels

### Testing

- Write tests for all new functionality
- Maintain 80%+ code coverage
- Run `pytest` before submitting PR
- Use descriptive test names: `test_should_return_404_when_user_not_found`

### Commit Messages

Follow conventional commits format:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Code style changes (formatting)
- `refactor:` Code refactoring
- `test:` Adding tests
- `chore:` Maintenance tasks

Example: `feat(cli): add --verbose flag to generate command`

### Documentation

- Update README.md if changing public API
- Add examples for new features
- Update CHANGELOG.md
- Write clear commit messages

## 🔧 Development Setup

```bash
# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run tests
pytest

# Run linting
black src/ tests/
flake8 src/ tests/
mypy src/

# Run all checks
./scripts/check.sh
```

## 📝 Areas to Contribute

### High Priority

- [ ] Additional LLM providers (Cohere, AI21, Aleph Alpha)
- [ ] More constraint validators (regex, range, custom)
- [ ] Performance optimizations
- [ ] Better error messages

### Medium Priority

- [ ] Additional output formats (XML, Protocol Buffers)
- [ ] Web UI improvements
- [ ] More examples and tutorials
- [ ] Documentation translations

### Documentation

- [ ] Fix typos
- [ ] Improve clarity
- [ ] Add more examples
- [ ] Translate to other languages

## 🐛 Reporting Bugs

When reporting bugs, please include:

1. UNI version (`uni --version`)
2. Python version
3. Operating system
4. Steps to reproduce
5. Expected behavior
6. Actual behavior
7. Error messages/logs

## 💡 Suggesting Features

We love feature suggestions! Please:

1. Check existing issues first
2. Describe the use case
3. Explain why current solutions don't work
4. Provide examples if possible

## 🏆 Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Added to our Hall of Fame

## 📞 Getting Help

- 💬 [Discord](https://discord.gg/uni) - Join our community
- 📧 Email: hello@uni.sh
- 🐛 [GitHub Issues](https://github.com/uni/uni/issues)

## 🎯 First Time Contributors

Looking for easy issues? Check for labels:
- `good first issue` - Great for beginners
- `help wanted` - We need your help!
- `documentation` - Improve docs

## 📜 Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md).

## 🙏 Thank You!

Every contribution helps make UNI better for everyone!
