PYTHON ?= python
ALLURE  ?= allure

.PHONY: install test test-bugs report serve clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest

# Показать реальные падения известных дефектов (без xfail)
test-bugs:
	$(PYTHON) -m pytest --runxfail -m bug

report:
	$(ALLURE) generate allure-results -o allure-report --clean

serve:
	$(ALLURE) serve allure-results

clean:
	rm -rf allure-results allure-report logs .pytest_cache
