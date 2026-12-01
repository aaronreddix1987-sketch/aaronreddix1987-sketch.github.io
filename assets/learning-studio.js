'use strict';

(() => {
  const tabList = document.querySelector('.ls-tabs');
  const tabs = Array.from(tabList.querySelectorAll('[role="tab"]'));
  const panels = tabs.map((tab) => document.getElementById(tab.getAttribute('aria-controls')));
  const selectTab = (next, focus = false) => {
    tabs.forEach((tab, index) => {
      const active = index === next;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
      panels[index].hidden = !active;
    });
    if (focus) tabs[next].focus();
  };
  tabs.forEach((tab, index) => {
    panels[index].setAttribute('role', 'tabpanel');
    panels[index].setAttribute('aria-labelledby', tab.id);
    panels[index].tabIndex = 0;
    tab.addEventListener('click', () => selectTab(index));
    tab.addEventListener('keydown', (event) => {
      const last = tabs.length - 1;
      const keys = {ArrowDown: (index + 1) % tabs.length, ArrowRight: (index + 1) % tabs.length,
        ArrowUp: (index + last) % tabs.length, ArrowLeft: (index + last) % tabs.length, Home: 0, End: last};
      if (!Object.hasOwn(keys, event.key)) return;
      event.preventDefault();
      selectTab(keys[event.key], true);
    });
  });
  selectTab(0);
  tabList.hidden = false;

  const practice = document.getElementById('practice-interactive');
  const lesson = Array.from(practice.querySelectorAll('.lesson-step'));
  const steps = Array.from(practice.querySelectorAll('.ls-steps li'));
  const choices = Array.from(practice.querySelectorAll('.ls-choice'));
  const feedback = document.getElementById('answer-feedback');
  const apply = document.getElementById('apply-button');
  const finish = document.getElementById('complete');
  const reset = document.getElementById('reset');
  const value = document.getElementById('progress-value');
  const progress = document.getElementById('progress-bar');
  const status = document.getElementById('progress-status');
  let completed = false;
  const showStep = (index) => {
    lesson.forEach((step, i) => {step.hidden = i !== index;});
    steps.forEach((step, i) => {
      if (i === index) step.setAttribute('aria-current', 'step');
      else step.removeAttribute('aria-current');
    });
    lesson[index].querySelector('h3').focus();
  };
  document.querySelectorAll('a[href="#practice"]').forEach((link) => {
    link.addEventListener('click', () => document.getElementById('practice-title').focus({preventScroll: true}));
  });
  practice.querySelectorAll('[data-step]').forEach((button) => {
    button.addEventListener('click', () => showStep(Number(button.dataset.step)));
  });
  const responses = {
    vague: 'The request is there, but “someone” isn’t an owner. Who is making the call, and by when?',
    clear: 'Yes. The front desk knows the request, the deadline, and how to close the loop.',
    late: 'The front desk owns it, but “when you get a chance” leaves out the caller’s deadline.'
  };
  choices.forEach((choice) => {
    choice.addEventListener('click', () => {
      const answer = choice.dataset.answer;
      choices.forEach((item) => item.setAttribute('aria-pressed', String(item === choice)));
      feedback.textContent = responses[answer];
      feedback.classList.toggle('correct', answer === 'clear');
      apply.disabled = answer !== 'clear';
    });
  });
  const updateProgress = () => {
    const count = completed ? 1 : 0;
    value.firstChild.nodeValue = String(count);
    progress.value = count;
    status.textContent = completed ? 'Sample lesson complete.' : 'No sample lessons completed yet.';
    finish.textContent = completed ? 'Lesson complete' : 'Mark lesson complete';
    finish.setAttribute('aria-disabled', String(completed));
    reset.hidden = !completed;
  };
  finish.addEventListener('click', () => {
    if (completed) return;
    completed = true;
    updateProgress();
  });
  reset.addEventListener('click', () => {
    completed = false;
    choices.forEach((choice) => choice.setAttribute('aria-pressed', 'false'));
    feedback.textContent = '';
    feedback.classList.remove('correct');
    apply.disabled = true;
    showStep(0);
    updateProgress();
  });
  practice.hidden = false;

  const workshop = document.querySelector('.ls-workshop details');
  workshop.addEventListener('toggle', () => {
    if (!workshop.open) workshop.querySelector('video').pause();
  });
})();
