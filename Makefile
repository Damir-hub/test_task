PYTHON ?= python
ALLURE  ?= allure

.PHONY: install test test-bugs report serve clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest

# Показать реальные падения известных дефектов (без xfail)
test-bugs:
	$(PYTHON) -m pytest --runxfail -m bug \
		--alluredir=allure-results-bugs --clean-alluredir

bugs-report:
	$(ALLURE) generate allure-results-bugs -o allure-report-bugs --clean

report:
	$(ALLURE) generate allure-results -o allure-report --clean

serve:
	$(ALLURE) serve allure-results

clean:
	rm -rf allure-results allure-report logs .pytest_cache
