const pathMatch = window.location.pathname.match(/^\/company\/(\d+)\/?$/);
const detailCompanyId = pathMatch ? Number(pathMatch[1]) : null;
const isDetailPage = Number.isInteger(detailCompanyId);

const state = {
  page: 1,
  limit: 10,
  search: "",
  industry: "",
  total: 0,
  hasNext: false,
  industries: new Set(),
};

const elements = {
  listHero: document.getElementById("list-hero"),
  listView: document.getElementById("list-view"),
  detailView: document.getElementById("detail-view"),
  form: document.getElementById("filters-form"),
  searchInput: document.getElementById("search-input"),
  industrySelect: document.getElementById("industry-select"),
  limitSelect: document.getElementById("limit-select"),
  resetButton: document.getElementById("reset-button"),
  companyList: document.getElementById("company-list"),
  loadingState: document.getElementById("loading-state"),
  errorState: document.getElementById("error-state"),
  errorMessage: document.getElementById("error-message"),
  emptyState: document.getElementById("empty-state"),
  resultsCount: document.getElementById("results-count"),
  resultsTitle: document.getElementById("results-title"),
  heroTotal: document.getElementById("hero-total"),
  heroPage: document.getElementById("hero-page"),
  paginationPage: document.getElementById("pagination-page"),
  paginationTotal: document.getElementById("pagination-total"),
  prevButton: document.getElementById("prev-button"),
  nextButton: document.getElementById("next-button"),
  cardTemplate: document.getElementById("company-card-template"),
  collectButton: document.getElementById("collect-button"),
  enrichButton: document.getElementById("enrich-button"),
  operationsMessage: document.getElementById("operations-message"),
  opsTotal: document.getElementById("ops-total"),
  opsCompleted: document.getElementById("ops-completed"),
  opsPending: document.getElementById("ops-pending"),
  opsFailed: document.getElementById("ops-failed"),
  collectLimitInput: document.getElementById("collect-limit-input"),
  detailContent: document.getElementById("detail-content"),
  detailLoadingState: document.getElementById("detail-loading-state"),
  detailErrorState: document.getElementById("detail-error-state"),
  detailErrorTitle: document.getElementById("detail-error-title"),
  detailErrorMessage: document.getElementById("detail-error-message"),
  detailCompanyName: document.getElementById("detail-company-name"),
  detailWebsite: document.getElementById("detail-website"),
  detailIndustry: document.getElementById("detail-industry"),
  detailIndustryText: document.getElementById("detail-industry-text"),
  detailBusinessModel: document.getElementById("detail-business-model"),
  detailBusinessModelText: document.getElementById("detail-business-model-text"),
  detailDescription: document.getElementById("detail-description"),
  detailSummary: document.getElementById("detail-summary"),
  detailUseCase: document.getElementById("detail-use-case"),
};

async function fetchJson(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Accept")) {
    headers.set("Accept", "application/json");
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });
  const contentType = response.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) {
    throw new Error("Expected JSON response but received a different content type.");
  }
  const payload = await response.json();
  if (!response.ok || !payload.success) {
    throw new Error(payload?.error?.detail || payload?.message || "Request failed.");
  }
  return payload;
}

async function fetchCompanies() {
  setLoading(true);
  hideError();

  const params = new URLSearchParams({
    page: String(state.page),
    limit: String(state.limit),
  });

  if (state.search) {
    params.set("search", state.search);
  }

  if (state.industry) {
    params.set("industry", state.industry);
  }

  try {
    const payload = await fetchJson(`/companies?${params.toString()}`);
    renderCompanies(payload.data);
    applyMeta(payload.meta);
    collectIndustries(payload.data);
    syncIndustryOptions();
  } catch (error) {
    renderCompanies([]);
    setError(error instanceof Error ? error.message : "Unknown error.");
  } finally {
    setLoading(false);
  }
}

async function fetchCompanyDetail(companyId) {
  setDetailLoading(true);
  hideDetailError();

  try {
    const payload = await fetchJson(`/companies/${companyId}`);
    renderCompanyDetail(payload.data);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error.";
    const isNotFound = message.includes("was not found");
    setDetailError(
      isNotFound ? "Company not found" : "Unable to load company details",
      message
    );
  } finally {
    setDetailLoading(false);
  }
}

async function fetchOperationsStatus() {
  try {
    const payload = await fetchJson("/operations/status");
    elements.opsTotal.textContent = payload.data.total_companies;
    elements.opsCompleted.textContent = payload.data.completed;
    elements.opsPending.textContent = payload.data.pending;
    elements.opsFailed.textContent = payload.data.failed;
  } catch {
    elements.opsTotal.textContent = "—";
    elements.opsCompleted.textContent = "—";
    elements.opsPending.textContent = "—";
    elements.opsFailed.textContent = "—";
  }
}

async function runOperation(endpoint, button, successFormatter, body) {
  setOperationsMessage("", false, true);
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "Working...";

  try {
    const options = { method: "POST" };
    if (body !== undefined) {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(body);
    }

    const payload = await fetchJson(endpoint, options);
    setOperationsMessage(successFormatter(payload.data), false, false);

    if (isDetailPage) {
      await Promise.all([fetchCompanyDetail(detailCompanyId), fetchOperationsStatus()]);
    } else {
      await Promise.all([fetchCompanies(), fetchOperationsStatus()]);
    }
  } catch (error) {
    setOperationsMessage(
      error instanceof Error ? error.message : "Operation failed.",
      true,
      false
    );
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
}

function readCollectLimit() {
  const raw = elements.collectLimitInput.value.trim();
  if (!raw) {
    return null;
  }

  const parsed = Number(raw);
  if (!Number.isInteger(parsed) || parsed < 1) {
    throw new Error("Collect limit must be a positive integer.");
  }

  return parsed;
}

function renderCompanies(companies) {
  elements.companyList.innerHTML = "";

  if (!companies.length) {
    elements.emptyState.classList.remove("hidden");
    return;
  }

  elements.emptyState.classList.add("hidden");

  for (const company of companies) {
    const fragment = elements.cardTemplate.content.cloneNode(true);
    const card = fragment.querySelector(".company-card");
    card.href = `/company/${company.id}`;
    fragment.querySelector(".company-id").textContent = `ID ${company.id}`;
    fragment.querySelector(".company-name").textContent = company.company_name;
    fragment.querySelector(".industry-pill").textContent = company.industry;
    fragment.querySelector(".model-pill").textContent = company.business_model;
    fragment.querySelector(".company-summary").textContent = company.summary;
    elements.companyList.appendChild(fragment);
  }
}

function renderCompanyDetail(company) {
  elements.detailContent.classList.remove("hidden");
  elements.detailCompanyName.textContent = company.company_name;
  elements.detailIndustry.textContent = company.industry;
  elements.detailIndustryText.textContent = company.industry;
  elements.detailBusinessModel.textContent = company.business_model;
  elements.detailBusinessModelText.textContent = company.business_model;
  elements.detailDescription.textContent = company.description;
  elements.detailSummary.textContent = company.summary;
  elements.detailUseCase.textContent = company.use_case;

  if (company.website) {
    const link = document.createElement("a");
    link.className = "detail-link";
    link.href = company.website;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = "Visit website";
    elements.detailWebsite.replaceChildren(link);
  } else {
    elements.detailWebsite.textContent = "Not available";
  }

  document.title = `${company.company_name} | Company Research Platform`;
}

function applyMeta(meta) {
  state.total = meta.total;
  state.hasNext = meta.has_next;

  elements.resultsCount.textContent = `${meta.total} result${meta.total === 1 ? "" : "s"}`;
  elements.heroTotal.textContent = `${meta.total} compan${meta.total === 1 ? "y" : "ies"}`;
  elements.heroPage.textContent = `Page ${meta.page}`;
  elements.paginationPage.textContent = `Page ${meta.page}`;
  elements.paginationTotal.textContent = `${meta.total} total`;
  elements.prevButton.disabled = meta.page <= 1;
  elements.nextButton.disabled = !meta.has_next;

  if (state.search || state.industry) {
    const parts = [];
    if (state.search) {
      parts.push(`"${state.search}"`);
    }
    if (state.industry) {
      parts.push(state.industry);
    }
    elements.resultsTitle.textContent = `Filtered companies: ${parts.join(" · ")}`;
  } else {
    elements.resultsTitle.textContent = "Company directory";
  }
}

function collectIndustries(companies) {
  for (const company of companies) {
    if (company.industry && company.industry !== "Unknown") {
      state.industries.add(company.industry);
    }
  }
}

function syncIndustryOptions() {
  const currentOptions = new Set(
    Array.from(elements.industrySelect.options).map((option) => option.value)
  );

  Array.from(state.industries)
    .sort((a, b) => a.localeCompare(b))
    .forEach((industry) => {
      if (currentOptions.has(industry)) {
        return;
      }

      const option = document.createElement("option");
      option.value = industry;
      option.textContent = industry;
      elements.industrySelect.appendChild(option);
    });

  elements.industrySelect.value = state.industry;
}

function setLoading(isLoading) {
  elements.loadingState.classList.toggle("hidden", !isLoading);
  elements.prevButton.disabled = isLoading || state.page <= 1;
  elements.nextButton.disabled = isLoading || !state.hasNext;
}

function setError(message) {
  elements.errorMessage.textContent = message;
  elements.errorState.classList.remove("hidden");
}

function hideError() {
  elements.errorState.classList.add("hidden");
}

function setDetailLoading(isLoading) {
  elements.detailLoadingState.classList.toggle("hidden", !isLoading);
  if (isLoading) {
    elements.detailContent.classList.add("hidden");
    elements.detailErrorState.classList.add("hidden");
  }
}

function setDetailError(title, message) {
  elements.detailErrorTitle.textContent = title;
  elements.detailErrorMessage.textContent = message;
  elements.detailErrorState.classList.remove("hidden");
  elements.detailContent.classList.add("hidden");
}

function hideDetailError() {
  elements.detailErrorState.classList.add("hidden");
}

function resetFilters() {
  state.search = "";
  state.industry = "";
  state.page = 1;
  state.limit = 10;

  elements.searchInput.value = "";
  elements.industrySelect.value = "";
  elements.limitSelect.value = "10";
}

function setOperationsMessage(message, isError, isHidden) {
  elements.operationsMessage.textContent = message;
  elements.operationsMessage.classList.toggle("hidden", isHidden);
  elements.operationsMessage.classList.toggle("is-error", isError);
}

function bindListEvents() {
  elements.form.addEventListener("submit", (event) => {
    event.preventDefault();
    state.search = elements.searchInput.value.trim();
    state.industry = elements.industrySelect.value;
    state.limit = Number(elements.limitSelect.value);
    state.page = 1;
    fetchCompanies();
  });

  elements.resetButton.addEventListener("click", () => {
    resetFilters();
    fetchCompanies();
  });

  elements.prevButton.addEventListener("click", () => {
    if (state.page <= 1) {
      return;
    }
    state.page -= 1;
    fetchCompanies();
  });

  elements.nextButton.addEventListener("click", () => {
    if (!state.hasNext) {
      return;
    }
    state.page += 1;
    fetchCompanies();
  });
}

function bindOperationEvents() {
  elements.collectButton.addEventListener("click", () => {
    try {
      const limit = readCollectLimit();
      runOperation(
        "/operations/collect",
        elements.collectButton,
        (data) => {
          return `Collection finished: ${data.inserted} inserted, ${data.skipped} skipped from ${data.collected} collected records.`;
        },
        limit === null ? undefined : { limit }
      );
    } catch (error) {
      setOperationsMessage(
        error instanceof Error ? error.message : "Invalid collect limit.",
        true,
        false
      );
    }
  });

  elements.enrichButton.addEventListener("click", () => {
    runOperation("/operations/enrich", elements.enrichButton, (data) => {
      return `Enrichment finished: ${data.completed} completed, ${data.failed} failed out of ${data.processed} processed companies.`;
    });
  });
}

function init() {
  bindOperationEvents();

  if (isDetailPage) {
    elements.listHero.classList.add("hidden");
    elements.listView.classList.add("hidden");
    elements.detailView.classList.remove("hidden");
    fetchOperationsStatus();
    fetchCompanyDetail(detailCompanyId);
    return;
  }

  elements.listHero.classList.remove("hidden");
  elements.detailView.classList.add("hidden");
  bindListEvents();
  Promise.all([fetchCompanies(), fetchOperationsStatus()]);
}

init();
