(() => {
  const STORAGE_KEY = "webdev-school-progress-v1";
  const course = window.COURSE;
  const nav = document.querySelector("#course-nav");
  const view = document.querySelector("#view");
  const breadcrumb = document.querySelector("#breadcrumb-current");
  const toast = document.querySelector("#toast");

  const emptyProgress = () => ({
    tasks: {},
    quizzes: {},
    capstone: {}
  });

  let progress = loadProgress();
  let currentView = { type: "overview" };
  let quizFeedback = {};
  let toastTimer;

  function loadProgress() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (!saved) return emptyProgress();
      const parsed = JSON.parse(saved);
      return {
        tasks: parsed.tasks || {},
        quizzes: parsed.quizzes || {},
        capstone: parsed.capstone || {}
      };
    } catch (error) {
      window.setTimeout(() => showToast("Saved progress could not be read. New progress will be saved from here."), 0);
      return emptyProgress();
    }
  }

  function saveProgress() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));
      return true;
    } catch (error) {
      showToast("Progress could not be saved in this browser.");
      return false;
    }
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[character]);
  }

  function countTasks() {
    return course.modules.reduce((total, module) => total + module.tasks.length, 0);
  }

  function taskKey(moduleIndex, taskIndex) {
    return `${moduleIndex}-${taskIndex}`;
  }

  function completedTaskCount() {
    return Object.values(progress.tasks).filter(Boolean).length;
  }

  function completedQuizCount() {
    return Object.values(progress.quizzes).filter(Boolean).length;
  }

  function completedCapstoneCount() {
    return Object.values(progress.capstone).filter(Boolean).length;
  }

  function totalProgressItems() {
    return countTasks() + course.modules.length + course.capstone.items.length;
  }

  function completedProgressItems() {
    return completedTaskCount() + completedQuizCount() + completedCapstoneCount();
  }

  function percentComplete() {
    return Math.round((completedProgressItems() / totalProgressItems()) * 100);
  }

  function moduleProgress(moduleIndex) {
    const module = course.modules[moduleIndex];
    const tasksDone = module.tasks.reduce(
      (total, _, taskIndex) => total + (progress.tasks[taskKey(moduleIndex, taskIndex)] ? 1 : 0),
      0
    );
    return {
      done: tasksDone === module.tasks.length && Boolean(progress.quizzes[moduleIndex]),
      tasksDone,
      total: module.tasks.length
    };
  }

  function showToast(message) {
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3200);
  }

  function renderNavigation() {
    const moduleLinks = course.modules.map((module, index) => {
      const status = moduleProgress(index);
      const active = currentView.type === "module" && currentView.index === index;
      return `
        <button class="nav-item ${active ? "is-active" : ""}" type="button" data-action="open-module" data-index="${index}" ${active ? 'aria-current="page"' : ""}>
          <span class="nav-number ${status.done ? "is-done" : ""}">${status.done ? "✓" : String(index + 1).padStart(2, "0")}</span>
          <span class="nav-copy"><span class="nav-title">${escapeHtml(module.title)}</span><span class="nav-meta">${status.tasksDone}/${status.total} tasks</span></span>
          ${status.done ? '<span class="nav-check" aria-label="Completed">✓</span>' : ""}
        </button>`;
    }).join("");
    const capstoneActive = currentView.type === "capstone";
    const capstoneDone = completedCapstoneCount() === course.capstone.items.length;
    nav.innerHTML = `${moduleLinks}
      <button class="nav-item capstone-nav ${capstoneActive ? "is-active" : ""}" type="button" data-action="open-capstone" ${capstoneActive ? 'aria-current="page"' : ""}>
        <span class="nav-number capstone-number">${capstoneDone ? "✓" : "✦"}</span>
        <span class="nav-copy"><span class="nav-title">Final project</span><span class="nav-meta">${completedCapstoneCount()}/${course.capstone.items.length} criteria</span></span>
      </button>`;
  }

  function renderLesson(markup) {
    const fragment = document.createDocumentFragment();
    const lines = markup.split("\n");
    let paragraph = [];
    let listItems = [];
    let codeLines = [];
    let inCode = false;
    let codeLanguage = "";

    const flushParagraph = () => {
      if (!paragraph.length) return;
      const element = document.createElement("p");
      element.textContent = paragraph.join(" ");
      fragment.append(element);
      paragraph = [];
    };
    const flushList = () => {
      if (!listItems.length) return;
      const list = document.createElement("ul");
      listItems.forEach((text) => {
        const item = document.createElement("li");
        item.textContent = text;
        list.append(item);
      });
      fragment.append(list);
      listItems = [];
    };
    const flushCode = () => {
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      if (codeLanguage) code.className = `language-${codeLanguage}`;
      code.textContent = codeLines.join("\n");
      pre.append(code);
      fragment.append(pre);
      codeLines = [];
      codeLanguage = "";
    };

    lines.forEach((line) => {
      if (line.startsWith("```")) {
        if (inCode) {
          flushCode();
          inCode = false;
        } else {
          flushParagraph();
          flushList();
          codeLanguage = line.slice(3).trim();
          inCode = true;
        }
        return;
      }
      if (inCode) {
        codeLines.push(line);
        return;
      }
      if (line.startsWith("## ")) {
        flushParagraph();
        flushList();
        const heading = document.createElement("h3");
        heading.textContent = line.slice(3);
        fragment.append(heading);
      } else if (line.startsWith("- ")) {
        flushParagraph();
        listItems.push(line.slice(2));
      } else if (!line.trim()) {
        flushParagraph();
        flushList();
      } else {
        paragraph.push(line.trim());
      }
    });
    flushParagraph();
    flushList();
    if (inCode) flushCode();
    return fragment;
  }

  function renderOverview() {
    const nextModuleIndex = course.modules.findIndex((_, index) => !moduleProgress(index).done);
    const allModulesDone = nextModuleIndex === -1;
    const continueIndex = allModulesDone ? course.modules.length - 1 : nextModuleIndex;
    const percentage = percentComplete();
    const moduleCards = course.modules.map((module, index) => {
      const status = moduleProgress(index);
      return `
        <button class="module-card" type="button" data-action="open-module" data-index="${index}">
          <span class="module-card-top"><span class="module-card-number">${String(index + 1).padStart(2, "0")}</span><span class="module-card-status ${status.done ? "is-done" : ""}">${status.done ? "Complete" : `${status.tasksDone}/${status.total} tasks`}</span></span>
          <span class="module-card-title">${escapeHtml(module.title)}</span>
          <span class="module-card-description">${escapeHtml(module.description)}</span>
          <span class="module-card-bottom"><span>${escapeHtml(module.eyebrow)}</span><span aria-hidden="true">↗</span></span>
        </button>`;
    }).join("");

    view.innerHTML = `
      <section class="welcome-hero">
        <div class="hero-copy">
          <span class="eyebrow-pill"><span class="pill-dot"></span> YOUR SELF-PACED COURSE</span>
          <h1>Make the web.<br /><span>Make it yours.</span></h1>
          <p>${escapeHtml(course.subtitle)}</p>
          <button class="primary-button" type="button" data-action="${allModulesDone ? "open-capstone" : "open-module"}" data-index="${continueIndex}">${completedProgressItems() ? "Continue learning" : "Start learning"} <span aria-hidden="true">→</span></button>
        </div>
        <div class="hero-art" aria-hidden="true">
          <div class="orbit orbit-one"></div><div class="orbit orbit-two"></div>
          <div class="planet"><span>&lt;/&gt;</span></div>
          <span class="float-tag tag-html">HTML</span><span class="float-tag tag-css">CSS</span><span class="float-tag tag-js">JS</span>
          <span class="spark spark-one">✳</span><span class="spark spark-two">✦</span>
        </div>
      </section>

      <section class="progress-panel" aria-label="Course progress">
        <div class="progress-heading"><div><span class="section-kicker">YOUR JOURNEY</span><h2>Progress overview</h2></div><strong class="progress-percent">${percentage}%</strong></div>
        <div class="progress-track" role="progressbar" aria-label="Course completion" aria-valuenow="${percentage}" aria-valuemin="0" aria-valuemax="100"><span style="width:${percentage}%"></span></div>
        <div class="progress-stats">
          <div><strong>${completedTaskCount()}<span>/${countTasks()}</span></strong><small>hands-on tasks</small></div>
          <div><strong>${completedQuizCount()}<span>/${course.modules.length}</span></strong><small>knowledge checks</small></div>
          <div><strong>${completedCapstoneCount()}<span>/${course.capstone.items.length}</span></strong><small>capstone criteria</small></div>
          <div class="progress-quote">“The secret of getting ahead is getting started.” <span>— Mark Twain</span></div>
        </div>
      </section>

      <section class="modules-section">
        <div class="section-heading"><div><span class="section-kicker">THE CURRICULUM</span><h2>Choose your next step</h2></div><span class="module-count">${course.modules.length} modules <span aria-hidden="true">·</span> 1 capstone</span></div>
        <div class="module-grid">${moduleCards}
          <button class="module-card capstone-card" type="button" data-action="open-capstone">
            <span class="module-card-top"><span class="module-card-number">✦</span><span class="module-card-status">${completedCapstoneCount()}/${course.capstone.items.length} criteria</span></span>
            <span class="module-card-title">${escapeHtml(course.capstone.title)}</span>
            <span class="module-card-description">${escapeHtml(course.capstone.description)}</span>
            <span class="module-card-bottom"><span>PUT IT ALL TOGETHER</span><span aria-hidden="true">↗</span></span>
          </button>
        </div>
      </section>`;
    breadcrumb.textContent = "Overview";
    view.focus({ preventScroll: true });
  }

  function renderModule(moduleIndex) {
    const module = course.modules[moduleIndex];
    const status = moduleProgress(moduleIndex);
    const taskCards = module.tasks.map((task, taskIndex) => {
      const key = taskKey(moduleIndex, taskIndex);
      const done = Boolean(progress.tasks[key]);
      return `
        <article class="task-card ${done ? "is-complete" : ""}">
          <div class="task-number">${String(taskIndex + 1).padStart(2, "0")}</div>
          <div class="task-content">
            <div class="task-title-row"><h3>${escapeHtml(task.title)}</h3><span class="task-state">${done ? "DONE" : "PRACTICE"}</span></div>
            <p>${escapeHtml(task.text)}</p>
            <div class="task-files"><span class="file-label">YOUR FILE${task.files.length > 1 ? "S" : ""}</span>${task.files.map((file) => `<code>${escapeHtml(file)}</code>`).join("")}</div>
            <details class="hint-details"><summary><span aria-hidden="true">✦</span> Need a hint?</summary><p>${escapeHtml(task.hint)}</p></details>
          </div>
          <button class="task-toggle ${done ? "is-complete" : ""}" type="button" data-action="toggle-task" data-module="${moduleIndex}" data-task="${taskIndex}" aria-pressed="${done}">${done ? "Completed ✓" : "Mark complete"}</button>
        </article>`;
    }).join("");
    const quiz = module.quiz;
    const quizDone = Boolean(progress.quizzes[moduleIndex]);
    const feedback = quizFeedback[moduleIndex];
    const options = quiz.options.map((option, optionIndex) => `
      <label class="quiz-option ${feedback && feedback.selected === optionIndex ? (feedback.correct ? "is-correct" : "is-wrong") : ""}">
        <input type="radio" name="module-quiz" value="${optionIndex}" ${feedback && feedback.selected === optionIndex ? "checked" : ""} />
        <span class="option-letter">${String.fromCharCode(65 + optionIndex)}</span><span>${escapeHtml(option)}</span>
      </label>`).join("");
    const feedbackMarkup = feedback
      ? `<p class="quiz-feedback ${feedback.correct ? "is-correct" : "is-wrong"}" role="status">${feedback.correct ? "That’s right! " : "Not quite. "}${escapeHtml(quiz.explanation)}</p>`
      : quizDone
        ? `<p class="quiz-feedback is-correct" role="status">Knowledge check passed. ${escapeHtml(quiz.explanation)}</p>`
        : "";

    view.innerHTML = `
      <section class="module-hero">
        <div class="module-hero-copy"><span class="section-kicker">${escapeHtml(module.eyebrow)} <span class="hero-separator">/</span> MODULE ${String(moduleIndex + 1).padStart(2, "0")}</span>
          <h1>${escapeHtml(module.title)}</h1><p>${escapeHtml(module.description)}</p>
          <div class="module-progress-label"><span>${status.done ? "Module complete" : `${status.tasksDone} of ${status.total} tasks complete`}</span><span>${status.done ? "✓" : `${Math.round((status.tasksDone / status.total) * 100)}%`}</span></div>
          <div class="progress-track slim"><span style="width:${status.done ? 100 : Math.round((status.tasksDone / status.total) * 100)}%"></span></div>
        </div>
        <div class="module-hero-decoration" aria-hidden="true"><span class="deco-number">${String(moduleIndex + 1).padStart(2, "0")}</span><span class="deco-orbit"></span><span class="deco-star">✳</span></div>
      </section>
      <div class="lesson-layout">
        <section class="lesson-panel">
          <div class="content-heading"><span class="content-icon">✎</span><div><span class="section-kicker">LESSON NOTES</span><h2>Learn the concepts</h2></div></div>
          <div class="lesson-content"></div>
        </section>
        <aside class="lesson-aside">
          <div class="aside-card"><span class="aside-icon">◷</span><div><strong>Learn at your pace</strong><p>Read the lesson, try the exercises, and come back whenever you like.</p></div></div>
          <div class="aside-card accent-aside"><span class="aside-icon">⌘</span><div><strong>Practice in your editor</strong><p>Create the listed files in your course workspace and experiment as you go.</p></div></div>
        </aside>
      </div>
      <section class="tasks-section">
        <div class="section-heading"><div><span class="section-kicker">HANDS-ON PRACTICE</span><h2>Try it yourself</h2></div><span class="task-count">${status.tasksDone} / ${status.total} complete</span></div>
        <div class="task-list">${taskCards}</div>
      </section>
      <section class="quiz-panel">
        <div class="quiz-top"><span class="quiz-icon">?</span><div><span class="section-kicker">QUICK KNOWLEDGE CHECK</span><h2>Before you move on...</h2></div><span class="quiz-status ${quizDone ? "is-done" : ""}">${quizDone ? "PASSED ✓" : "1 QUESTION"}</span></div>
        <p class="quiz-question">${escapeHtml(quiz.question)}</p>
        <form class="quiz-form" data-module="${moduleIndex}">
          <fieldset><legend class="sr-only">${escapeHtml(quiz.question)}</legend>${options}</fieldset>
          <div class="quiz-actions"><button class="secondary-button" type="submit">${quizDone ? "Try again" : "Check answer"} <span aria-hidden="true">→</span></button>${feedbackMarkup}</div>
        </form>
      </section>
      <div class="lesson-footer-nav">
        <button class="text-button" type="button" data-action="previous-module" ${moduleIndex === 0 ? "disabled" : ""}><span aria-hidden="true">←</span> Previous module</button>
        <button class="primary-button" type="button" data-action="${moduleIndex === course.modules.length - 1 ? "open-capstone" : "next-module"}" data-index="${moduleIndex + 1}">${moduleIndex === course.modules.length - 1 ? "Go to capstone" : "Next module"} <span aria-hidden="true">→</span></button>
      </div>`;
    view.querySelector(".lesson-content").append(renderLesson(module.lesson));
    breadcrumb.textContent = module.title;
    view.focus({ preventScroll: true });
  }

  function renderCapstone() {
    const capstone = course.capstone;
    const doneCount = completedCapstoneCount();
    const checks = capstone.items.map((item, index) => {
      const done = Boolean(progress.capstone[index]);
      return `
        <label class="capstone-check ${done ? "is-complete" : ""}">
          <input type="checkbox" data-action="toggle-capstone" data-index="${index}" ${done ? "checked" : ""} />
          <span class="checkmark" aria-hidden="true">${done ? "✓" : ""}</span>
          <span>${escapeHtml(item)}</span>
          <span class="check-status">${done ? "DONE" : "TO DO"}</span>
        </label>`;
    }).join("");
    view.innerHTML = `
      <section class="module-hero capstone-hero">
        <div class="module-hero-copy"><span class="section-kicker">THE FINAL BUILD <span class="hero-separator">/</span> CAPSTONE</span>
          <h1>${escapeHtml(capstone.title)}</h1><p>${escapeHtml(capstone.description)}</p>
          <div class="module-progress-label"><span>${doneCount === capstone.items.length ? "Capstone complete — incredible work!" : `${doneCount} of ${capstone.items.length} criteria checked`}</span><span>${Math.round((doneCount / capstone.items.length) * 100)}%</span></div>
          <div class="progress-track slim"><span style="width:${Math.round((doneCount / capstone.items.length) * 100)}%"></span></div>
        </div>
        <div class="module-hero-decoration capstone-decoration" aria-hidden="true"><span class="deco-number">✦</span><span class="deco-orbit"></span><span class="deco-star">✳</span></div>
      </section>
      <section class="capstone-layout">
        <article class="lesson-panel capstone-brief"><div class="content-heading"><span class="content-icon">✎</span><div><span class="section-kicker">PROJECT BRIEF</span><h2>Build something real</h2></div></div><div class="lesson-content"></div></article>
        <aside class="capstone-checklist"><div class="content-heading"><span class="content-icon checklist-icon">✓</span><div><span class="section-kicker">SELF-ASSESSMENT</span><h2>Project checklist</h2></div></div><p class="checklist-intro">Check off each requirement when your app is ready. Your checklist is saved on this device.</p><div class="checklist-items">${checks}</div></aside>
      </section>
      <div class="lesson-footer-nav"><button class="text-button" type="button" data-action="previous-module"><span aria-hidden="true">←</span> Back to last module</button><button class="secondary-button" type="button" data-action="go-overview">Course overview</button></div>`;
    view.querySelector(".lesson-content").append(renderLesson(capstone.lesson));
    breadcrumb.textContent = "Capstone";
    view.focus({ preventScroll: true });
  }

  function render() {
    renderNavigation();
    if (currentView.type === "module") renderModule(currentView.index);
    else if (currentView.type === "capstone") renderCapstone();
    else renderOverview();
  }

  function openView(type, index) {
    currentView = { type, index };
    quizFeedback = {};
    render();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  nav.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    if (button.dataset.action === "open-capstone") {
      openView("capstone");
    } else {
      openView("module", Number(button.dataset.index));
    }
  });

  view.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const action = button.dataset.action;
    if (action === "open-module") openView("module", Number(button.dataset.index));
    if (action === "open-capstone") openView("capstone");
    if (action === "go-overview") openView("overview");
    if (action === "next-module") openView("module", Number(button.dataset.index));
    if (action === "previous-module") {
      if (currentView.type === "capstone") openView("module", course.modules.length - 1);
      else if (currentView.index > 0) openView("module", currentView.index - 1);
    }
    if (action === "toggle-task") {
      const key = taskKey(Number(button.dataset.module), Number(button.dataset.task));
      progress.tasks[key] = !progress.tasks[key];
      saveProgress();
      render();
      if (progress.tasks[key]) showToast("Task marked complete. Nice work!");
    }
  });

  view.addEventListener("change", (event) => {
    const input = event.target;
    if (input.matches('[data-action="toggle-capstone"]')) {
      progress.capstone[input.dataset.index] = input.checked;
      saveProgress();
      render();
      if (input.checked) showToast("Capstone criterion checked off.");
      return;
    }
    if (input.matches('input[name="module-quiz"]')) {
      const moduleIndex = Number(currentView.index);
      quizFeedback[moduleIndex] = { selected: Number(input.value), correct: false };
    }
  });

  view.addEventListener("submit", (event) => {
    const form = event.target.closest(".quiz-form");
    if (!form) return;
    event.preventDefault();
    const selected = form.querySelector('input[name="module-quiz"]:checked');
    const moduleIndex = Number(form.dataset.module);
    if (!selected) {
      showToast("Choose an answer before checking.");
      return;
    }
    const correct = Number(selected.value) === course.modules[moduleIndex].quiz.answer;
    quizFeedback[moduleIndex] = { selected: Number(selected.value), correct };
    if (correct) {
      progress.quizzes[moduleIndex] = true;
      saveProgress();
    }
    render();
    if (correct) showToast("Knowledge check passed!");
  });

  document.querySelector("[data-home]").addEventListener("click", (event) => {
    event.preventDefault();
    openView("overview");
  });

  document.querySelector("#reset-progress").addEventListener("click", () => {
    if (!window.confirm("Reset all course progress saved on this device? This cannot be undone.")) return;
    progress = emptyProgress();
    quizFeedback = {};
    saveProgress();
    openView("overview");
    showToast("Course progress reset.");
  });

  render();
})();
