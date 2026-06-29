// SmartHire AI - Core Application Script (Vanilla JS)

let state = {
  jobs: [],
  candidates: [],
  selectedJobId: '',
  matchData: null,
  activeTab: 'jobs', // 'jobs' | 'candidates' | 'matching'
  selectedCandDetail: null,
  weights: {
    semantic: 0.3,
    ontology: 0.4,
    experience: 0.2,
    domain: 0.1
  },
  loading: false,
  notification: null
};

// UI Element selectors
const root = document.getElementById('root');

function showNotification(msg, type = 'success') {
  state.notification = { msg, type };
  renderNotification();
  setTimeout(() => {
    state.notification = null;
    renderNotification();
  }, 4000);
}

function setState(updates) {
  state = { ...state, ...updates };
  render();
}

async function fetchJobs() {
  try {
    const res = await fetch('/api/jobs');
    if (res.ok) {
      const data = await res.json();
      setState({ jobs: data });
      if (data.length > 0 && !state.selectedJobId) {
        setState({ selectedJobId: data[0].id });
      }
    }
  } catch (e) {
    console.error("Error fetching jobs:", e);
  }
}

async function fetchCandidates() {
  try {
    const res = await fetch('/api/candidates');
    if (res.ok) {
      const data = await res.json();
      setState({ candidates: data });
    }
  } catch (e) {
    console.error("Error fetching candidates:", e);
  }
}

async function triggerMatch() {
  if (!state.selectedJobId) {
    showNotification('Please select or upload a Job Description first.', 'warning');
    return;
  }
  setState({ loading: true });
  try {
    const res = await fetch(`/api/jobs/${state.selectedJobId}/match`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state.weights)
    });
    if (res.ok) {
      const data = await res.json();
      setState({ matchData: data, selectedCandDetail: null });
      showNotification(`Analyzed and ranked ${data.rankings.length} candidates.`);
    } else {
      const err = await res.json();
      showNotification(err.detail || 'Matching failed.', 'danger');
    }
  } catch (e) {
    showNotification('Network error during matching.', 'danger');
  } finally {
    setState({ loading: false });
  }
}

async function loadDemoMocks() {
  setState({ loading: true });
  try {
    const demoCandidates = [
      {
        name: "John Doe",
        raw_text: `John Doe\njohn.doe@email.com\nSenior AI Engineer | TechCorp | Jan 2021 - Present\n- Architected machine learning infrastructure using Python, TensorFlow, and Docker.\n- Designed system workflows in cloud platforms with AWS.\nSoftware Engineer | DevCorp | Jun 2018 - Dec 2020\n- Developed web applications with Python and Django.\nSKILLS:\nPython, TensorFlow, Django, AWS, PostgreSQL, Docker, Git\nCERTIFICATIONS:\nAWS Certified Solutions Architect`
      },
      {
        name: "Jane Smith",
        raw_text: `Jane Smith\njane.smith@email.com\nFrontend Engineer | WebApps Ltd | Mar 2021 - Present\n- Created responsive interfaces using React, TypeScript, and Tailwind CSS.\nJunior Frontend Developer | AppStyle | Jan 2020 - Feb 2021\n- Maintained web codebases written in HTML, CSS, JavaScript, and Vue.\nSKILLS:\nJavaScript, TypeScript, React, Vue, HTML, CSS, Tailwind CSS, Docker, Git\nCERTIFICATIONS:\nCertified Kubernetes Administrator (CKA)`
      },
      {
        name: "Bob Johnson",
        raw_text: `Bob Johnson\nbob.johnson@email.com\nMachine Learning Engineer | NLP Solutions | Jan 2022 - Present\n- Built and fine-tuned BERT and transformer models using Python and PyTorch.\n- Exposed models via high-throughput web APIs using FastAPI.\nSoftware Engineer | CodeForge | Aug 2020 - Dec 2021\n- Created backend services using Python and Flask.\nSKILLS:\nPython, PyTorch, FastAPI, Flask, PostgreSQL, Redis, Machine Learning, Deep Learning, Git`
      }
    ];
    
    const demoJd = {
      title: "Senior Machine Learning Engineer",
      raw_text: `Senior Machine Learning Engineer\nExperience: 5+ years\n\nRequired Skills:\n- Strong programming experience in Python.\n- Deep familiarity with deep learning frameworks like PyTorch.\n- Experience building production services and APIs using FastAPI.\n- Familiarity with cloud services like AWS and container orchestration.`
    };

    // Upload JD
    const jdForm = new FormData();
    jdForm.append('title', demoJd.title);
    jdForm.append('raw_text', demoJd.raw_text);
    const jdRes = await fetch('/api/jobs', { method: 'POST', body: jdForm });
    const jdResult = await jdRes.json();

    // Upload Candidates
    for (const cand of demoCandidates) {
      const fileBlob = new Blob([cand.raw_text], { type: 'text/plain' });
      const candForm = new FormData();
      candForm.append('file', fileBlob, `${cand.name.toLowerCase().replace(' ', '_')}_resume.txt`);
      await fetch('/api/candidates', { method: 'POST', body: candForm });
    }

    showNotification("Demo mock data populated successfully!");
    await fetchJobs();
    await fetchCandidates();
    setState({ selectedJobId: jdResult.job_id, activeTab: 'matching' });
  } catch (e) {
    showNotification("Failed to load demo mocks.", "danger");
  } finally {
    setState({ loading: false });
  }
}

// UI RENDERING ENGINE
function renderNotification() {
  let existing = document.getElementById('toast-notification');
  if (existing) existing.remove();

  if (!state.notification) return;

  const notif = document.createElement('div');
  notif.id = 'toast-notification';
  notif.style.cssText = `
    position: fixed;
    top: 20px;
    right: 20px;
    z-index: 9999;
    padding: 1rem 1.5rem;
    border-radius: 10px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.5);
  `;
  
  const type = state.notification.type;
  notif.className = `pill ${type === 'danger' ? 'pill-danger' : type === 'warning' ? 'pill-warning' : 'pill-success'}`;
  
  const icon = type === 'danger' ? '❌ ' : type === 'warning' ? '⚠️ ' : '✅ ';
  notif.innerHTML = `
    <span>${icon}</span>
    <span style="margin-left: 0.5rem; text-transform: none; font-weight: 500">${state.notification.msg}</span>
  `;
  document.body.appendChild(notif);
}

function render() {
  root.innerHTML = '';
  
  // Render navbar
  const header = document.createElement('header');
  header.className = 'navbar';
  header.innerHTML = `
    <div class="brand">
      <span>🧠</span> SmartHire AI
      <span style="font-size: 0.75rem; vertical-align: middle; padding: 0.2rem 0.5rem; margin-left: 0.5rem; border-radius: 4px; background: rgba(255,255,255,0.1); color: var(--text-secondary)">v1.0 MVP</span>
    </div>
    <div class="flex-gap">
      <button id="tab-jobs" class="btn ${state.activeTab === 'jobs' ? 'btn-primary' : 'btn-secondary'}">
        💼 Job Profiles (${state.jobs.length})
      </button>
      <button id="tab-candidates" class="btn ${state.activeTab === 'candidates' ? 'btn-primary' : 'btn-secondary'}">
        👥 Resumes (${state.candidates.length})
      </button>
      <button id="tab-matching" class="btn ${state.activeTab === 'matching' ? 'btn-primary' : 'btn-secondary'}">
        ⚖️ Scoring Engine
      </button>
    </div>
  `;
  root.appendChild(header);

  // Set up Nav Tab Event Listeners
  header.querySelector('#tab-jobs').addEventListener('click', () => setState({ activeTab: 'jobs' }));
  header.querySelector('#tab-candidates').addEventListener('click', () => setState({ activeTab: 'candidates' }));
  header.querySelector('#tab-matching').addEventListener('click', () => setState({ activeTab: 'matching' }));

  // Main container
  const container = document.createElement('main');
  
  if (state.activeTab === 'jobs') {
    container.className = 'grid-layout';
    
    // 1. Create Job Form Card
    const formCard = document.createElement('div');
    formCard.className = 'glass-card';
    formCard.innerHTML = `
      <h2 style="margin-bottom: 1rem; background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent">Create Job Profile</h2>
      <form id="create-job-form">
        <div class="form-group">
          <label>Job Title</label>
          <input type="text" id="jd-title" placeholder="e.g. Senior Machine Learning Engineer" required />
        </div>
        <div class="form-group">
          <label>Job Description Text</label>
          <textarea rows="12" id="jd-text" placeholder="Paste the complete job description details here. Include required frameworks, certifications, domain keywords and requested experience..." required></textarea>
        </div>
        <button type="submit" ${state.loading ? 'disabled' : ''} class="btn btn-primary" style="width: 100%">
          ${state.loading ? 'Processing...' : '⚡ Parse & Register Job'}
        </button>
      </form>
      ${state.jobs.length === 0 ? `
        <div style="margin-top: 1.5rem; text-align: center">
          <p style="color: var(--text-secondary); font-size: 0.85rem; margin-bottom: 0.75rem">No data to test?</p>
          <button id="load-demo-btn" class="btn btn-secondary" style="width: 100%; border-style: dashed">
            📂 Load Demo Mock Stack
          </button>
        </div>
      ` : ''}
    `;
    
    formCard.querySelector('#create-job-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const title = formCard.querySelector('#jd-title').value;
      const raw_text = formCard.querySelector('#jd-text').value;
      
      setState({ loading: true });
      const formData = new FormData();
      formData.append('title', title);
      formData.append('raw_text', raw_text);
      
      try {
        const res = await fetch('/api/jobs', { method: 'POST', body: formData });
        if (res.ok) {
          const data = await res.json();
          showNotification(`Job description "${data.title}" parsed.`);
          await fetchJobs();
          setState({ selectedJobId: data.job_id, activeTab: 'matching' });
        } else {
          showNotification('Error parsed job.', 'danger');
        }
      } catch {
        showNotification('Connection failed.', 'danger');
      } finally {
        setState({ loading: false });
      }
    });

    const demoBtn = formCard.querySelector('#load-demo-btn');
    if (demoBtn) demoBtn.addEventListener('click', loadDemoMocks);

    // 2. Jobs List Card
    const listCard = document.createElement('div');
    listCard.className = 'glass-card';
    listCard.innerHTML = `
      <h2 style="margin-bottom: 1.5rem">Registered Job Descriptions</h2>
      ${state.jobs.length === 0 ? `
        <div style="padding: 3rem; text-align: center; color: var(--text-secondary)">
          <p>No job descriptions parsed yet. Use the creation card to start.</p>
        </div>
      ` : `
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Job Title</th>
                <th>Experience Requested</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody id="jobs-table-body"></tbody>
          </table>
        </div>
      `}
    `;

    if (state.jobs.length > 0) {
      const tbody = listCard.querySelector('#jobs-table-body');
      state.jobs.forEach(job => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td style="font-weight: 600">${job.title}</td>
          <td>${job.preferred_years} Years</td>
          <td>
            <button class="btn btn-secondary select-job-btn" data-id="${job.id}" style="padding: 0.4rem 0.8rem; font-size: 0.8rem">
              Select & Score ➔
            </button>
          </td>
        `;
        tr.querySelector('.select-job-btn').addEventListener('click', () => {
          setState({ selectedJobId: job.id, activeTab: 'matching', matchData: null });
        });
        tbody.appendChild(tr);
      });
    }

    container.appendChild(formCard);
    container.appendChild(listCard);
    
  } else if (state.activeTab === 'candidates') {
    container.className = 'glass-card';
    container.innerHTML = `
      <div class="flex-between" style="margin-bottom: 1.5rem">
        <h2>Candidate Talent Pool</h2>
        <div class="flex-gap">
          <label class="btn btn-primary" style="margin: 0">
            📤 Upload Resume PDF/TXT
            <input type="file" id="resume-file-input" accept=".pdf,.txt" style="display: none" />
          </label>
        </div>
      </div>
      ${state.candidates.length === 0 ? `
        <div style="padding: 4rem; text-align: center; border: 2px dashed var(--glass-border); border-radius: 12px">
          <p style="color: var(--text-secondary); margin-bottom: 1rem">No candidate profiles parsed in talent pool.</p>
          <button id="load-demo-btn-cand" class="btn btn-secondary">Load Mock Resumes</button>
        </div>
      ` : `
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Candidate Name</th>
                <th>Email Address</th>
                <th>Extracted Skills</th>
                <th>Experience</th>
                <th>Certifications</th>
              </tr>
            </thead>
            <tbody id="candidates-table-body"></tbody>
          </table>
        </div>
      `}
    `;

    const fileInput = container.querySelector('#resume-file-input');
    if (fileInput) {
      fileInput.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        setState({ loading: true });
        const formData = new FormData();
        formData.append('file', file);
        try {
          const res = await fetch('/api/candidates', { method: 'POST', body: formData });
          if (res.ok) {
            const data = await res.json();
            showNotification(`Parsed profile for ${data.name} successfully.`);
            await fetchCandidates();
          } else {
            showNotification('Failed to parse resume.', 'danger');
          }
        } catch {
          showNotification('Connection failed.', 'danger');
        } finally {
          setState({ loading: false });
        }
      });
    }

    const demoBtn = container.querySelector('#load-demo-btn-cand');
    if (demoBtn) demoBtn.addEventListener('click', loadDemoMocks);

    const tbody = container.querySelector('#candidates-table-body');
    if (tbody) {
      state.candidates.forEach(cand => {
        const tr = document.createElement('tr');
        const skillsSnippet = cand.parsed_profile.skills.slice(0, 6).map(s => `
          <span class="pill" style="background: rgba(255,255,255,0.05); text-transform: none; margin-right: 0.3rem">${s}</span>
        `).join('');
        
        const certsSnippet = cand.parsed_profile.certifications.length > 0 
          ? cand.parsed_profile.certifications.map(c => `<span class="pill pill-success" style="font-size: 0.65rem; margin-right: 0.3rem">${c}</span>`).join('')
          : '<span style="color: var(--text-secondary); font-size: 0.85rem">None</span>';

        tr.innerHTML = `
          <td style="font-weight: 600; color: var(--primary)">${cand.name}</td>
          <td>${cand.parsed_profile.email || 'N/A'}</td>
          <td>
            <div style="display: flex; flex-wrap: wrap; gap: 0.3rem">
              ${skillsSnippet}
              ${cand.parsed_profile.skills.length > 6 ? `<span style="font-size: 0.75rem; color: var(--text-secondary)">+${cand.parsed_profile.skills.length - 6} more</span>` : ''}
            </div>
          </td>
          <td>${cand.total_experience_years} Years</td>
          <td><div style="display: flex; gap: 0.3rem">${certsSnippet}</div></td>
        `;
        tbody.appendChild(tr);
      });
    }
    
  } else if (state.activeTab === 'matching') {
    container.className = 'grid-layout';
    
    // Sidebar Matching Controller
    const controllerCard = document.createElement('div');
    controllerCard.className = 'glass-card';
    
    const options = state.jobs.map(job => `
      <option value="${job.id}" ${state.selectedJobId === job.id ? 'selected' : ''}>${job.title}</option>
    `).join('');

    controllerCard.innerHTML = `
      <h3 style="margin-bottom: 1rem">Evaluation Target</h3>
      <div class="form-group">
        <label>Select Job Profile</label>
        <select id="select-job-target" style="width: 100%; padding: 0.75rem 1rem; background: rgba(255,255,255,0.05); border: 1px solid var(--glass-border); border-radius: 10px; color: white; outline: none">
          <option value="">Select job...</option>
          ${options}
        </select>
      </div>

      <div style="margin: 1.5rem 0; border-top: 1px solid var(--glass-border); paddingTop: 1rem">
        <h4 style="margin-bottom: 1rem; margin-top: 1rem">Coefficient Adjuster</h4>
        
        <div class="form-group">
          <div class="flex-between">
            <label>Semantic Match</label>
            <span style="color: var(--primary); font-weight: 600">${Math.round(state.weights.semantic * 100)}%</span>
          </div>
          <input type="range" id="weight-semantic" min="0" max="1" step="0.05" value="${state.weights.semantic}" style="width: 100%" />
        </div>

        <div class="form-group">
          <div class="flex-between">
            <label>Ontology Stacks</label>
            <span style="color: var(--primary); font-weight: 600">${Math.round(state.weights.ontology * 100)}%</span>
          </div>
          <input type="range" id="weight-ontology" min="0" max="1" step="0.05" value="${state.weights.ontology}" style="width: 100%" />
        </div>

        <div class="form-group">
          <div class="flex-between">
            <label>Experience Duration</label>
            <span style="color: var(--primary); font-weight: 600">${Math.round(state.weights.experience * 100)}%</span>
          </div>
          <input type="range" id="weight-experience" min="0" max="1" step="0.05" value="${state.weights.experience}" style="width: 100%" />
        </div>

        <div class="form-group">
          <div class="flex-between">
            <label>Domain Overlay</label>
            <span style="color: var(--primary); font-weight: 600">${Math.round(state.weights.domain * 100)}%</span>
          </div>
          <input type="range" id="weight-domain" min="0" max="1" step="0.05" value="${state.weights.domain}" style="width: 100%" />
        </div>
      </div>

      <button id="trigger-match-btn" ${state.loading || !state.selectedJobId ? 'disabled' : ''} class="btn btn-primary" style="width: 100%; padding: 1rem">
        ${state.loading ? 'Evaluating Model...' : '🔍 Trigger AI Match'}
      </button>
    `;

    // Sliders & selectors event handlers
    controllerCard.querySelector('#select-job-target').addEventListener('change', (e) => {
      setState({ selectedJobId: e.target.value, matchData: null });
    });
    
    const bindWeight = (id, key) => {
      controllerCard.querySelector(`#weight-${id}`).addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        const w = { ...state.weights, [key]: val };
        setState({ weights: w });
      });
    };
    bindWeight('semantic', 'semantic');
    bindWeight('ontology', 'ontology');
    bindWeight('experience', 'experience');
    bindWeight('domain', 'domain');

    controllerCard.querySelector('#trigger-match-btn').addEventListener('click', triggerMatch);

    // Matching Results Panel
    const resultsContainer = document.createElement('div');
    resultsContainer.style.cssText = 'display: flex; flex-direction: column; gap: 2rem;';
    
    const listCard = document.createElement('div');
    listCard.className = 'glass-card';
    listCard.innerHTML = `
      <h2 style="margin-bottom: 1rem">Ranked Talent Candidates</h2>
      ${!state.matchData ? `
        <div style="padding: 4rem; text-align: center; color: var(--text-secondary)">
          <p>Click "Trigger AI Match" to evaluate the candidate database against the selected Job Description.</p>
        </div>
      ` : `<div id="match-rankings-list" style="display: flex; flex-direction: column; gap: 1rem"></div>`}
    `;

    if (state.matchData) {
      const listDiv = listCard.querySelector('#match-rankings-list');
      state.matchData.rankings.forEach((rank, index) => {
        const profile = state.candidates.find(c => c.id === rank.candidate_id);
        const div = document.createElement('div');
        const isActive = state.selectedCandDetail?.candidate_id === rank.candidate_id;
        
        div.className = `list-item flex-between ${isActive ? 'active' : ''}`;
        div.style.cssText = 'border: 1px solid rgba(255,255,255,0.05); margin: 0;';
        div.innerHTML = `
          <div>
            <div class="flex-gap">
              <span style="font-weight: 800; color: var(--text-secondary)">#${index + 1}</span>
              <span style="font-weight: 700; fontSize: 1.1rem">${rank.name}</span>
              <span class="pill ${rank.confidence_score >= 0.8 ? 'pill-success' : 'pill-warning'}" style="font-size: 0.65rem">
                conf ${Math.round(rank.confidence_score * 100)}%
              </span>
            </div>
            <div class="flex-gap" style="margin-top: 0.5rem">
              <span style="font-size: 0.85rem; color: var(--text-secondary)">Exp: ${profile ? profile.total_experience_years : 'N/A'} Years</span>
              <span style="font-size: 0.85rem; color: var(--text-secondary)">•</span>
              <span style="font-size: 0.85rem; color: var(--text-secondary)">
                ${profile ? profile.parsed_profile.skills.slice(0, 4).join(', ') : ''}...
              </span>
            </div>
          </div>
          <div class="score-circle" style="--score: ${rank.total_score}">
            <span class="score-text">${Math.round(rank.total_score)}</span>
          </div>
        `;
        div.addEventListener('click', () => {
          setState({ selectedCandDetail: rank });
        });
        listDiv.appendChild(div);
      });
    }

    resultsContainer.appendChild(listCard);

    // Candidate Match Detail View
    if (state.selectedCandDetail) {
      const detailCard = document.createElement('div');
      detailCard.className = 'glass-card';
      detailCard.style.animation = 'fadeIn 0.3s ease';
      
      const rank = state.selectedCandDetail;
      const profile = state.candidates.find(c => c.id === rank.candidate_id);
      
      const explanationsHtml = rank.explanations.map(exp => {
        const isAlert = exp.includes('Missing') || exp.includes('Warning');
        return `
          <li style="
            padding: 0.5rem 0.75rem; 
            margin-bottom: 0.5rem; 
            border-radius: 6px; 
            background: ${isAlert ? 'rgba(239, 68, 68, 0.08)' : 'rgba(255,255,255,0.02)'};
            border-left: 3px solid ${isAlert ? 'var(--danger)' : 'var(--primary)'};
            font-size: 0.9rem;
          ">
            ${exp}
          </li>
        `;
      }).join('');

      const gapHtml = rank.missing_critical_skills.length > 0 ? `
        <div class="alert-box" style="background: rgba(239, 68, 68, 0.05); border: 1px solid rgba(239, 68, 68, 0.15); color: #fca5a5; margin-bottom: 1.5rem">
          <h4 style="font-size: 0.95rem; font-weight: 700; margin-bottom: 0.25rem">Missing Critical Skills Gap</h4>
          <p style="font-size: 0.85rem">
            This profile lacks direct or transferable skills for: <span style="font-weight: 700">${rank.missing_critical_skills.join(', ')}</span>.
          </p>
        </div>
      ` : '';

      const rolesHtml = profile?.parsed_profile.roles.map(role => `
        <div style="margin-bottom: 1.5rem; position: relative">
          <div style="position: absolute; left: -27px; top: 5px; width: 12px; height: 12px; border-radius: 50%; background: var(--primary); box-shadow: 0 0 10px var(--primary)"></div>
          <div class="flex-between">
            <h5 style="font-weight: 700; color: white">${role.title}</h5>
            <span style="font-size: 0.8rem; color: var(--text-secondary)">
              ${Math.round(role.duration_months / 12 * 10) / 10} yrs (${role.duration_months} mos)
            </span>
          </div>
          <p style="font-size: 0.8rem; color: var(--text-secondary); font-style: italic; margin-bottom: 0.4rem">${role.company}</p>
          <div style="display: flex; flex-wrap: wrap; gap: 0.25rem; margin-top: 0.4rem">
            ${role.skills_used.map(sk => `<span class="pill" style="background: rgba(99, 102, 241, 0.08); color: #a5b4fc; border: 1px solid rgba(99, 102, 241, 0.15); font-size: 0.65rem; text-transform: none">${sk}</span>`).join('')}
          </div>
        </div>
      `).join('') || '';

      detailCard.innerHTML = `
        <div class="flex-between" style="border-bottom: 1px solid var(--glass-border); padding-bottom: 1rem; margin-bottom: 1.5rem">
          <div>
            <h2 style="color: var(--primary)">${rank.name}</h2>
            <p style="color: var(--text-secondary); font-size: 0.9rem">Detailed Match Evaluation breakdown</p>
          </div>
          <div class="score-circle" style="--score: ${rank.total_score}; width: 80px; height: 80px">
            <span class="score-text" style="font-size: 1.3rem">${Math.round(rank.total_score)}%</span>
          </div>
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 1.5rem">
          <div class="glass-card" style="padding: 1rem; text-align: center; background: rgba(255,255,255,0.01)">
            <h5 style="color: var(--text-secondary); font-size: 0.75rem; text-transform: uppercase; margin-bottom: 0.5rem">Semantic Similarity</h5>
            <p style="font-size: 1.5rem; font-weight: 700">${rank.breakdown.semantic_similarity_score}%</p>
          </div>
          <div class="glass-card" style="padding: 1rem; text-align: center; background: rgba(255,255,255,0.01)">
            <h5 style="color: var(--text-secondary); font-size: 0.75rem; text-transform: uppercase; margin-bottom: 0.5rem">Skills Ontology</h5>
            <p style="font-size: 1.5rem; font-weight: 700">${rank.breakdown.ontology_skills_score}%</p>
          </div>
          <div class="glass-card" style="padding: 1rem; text-align: center; background: rgba(255,255,255,0.01)">
            <h5 style="color: var(--text-secondary); font-size: 0.75rem; text-transform: uppercase; margin-bottom: 0.5rem">Experience Depth</h5>
            <p style="font-size: 1.5rem; font-weight: 700">${rank.breakdown.experience_depth_score}%</p>
          </div>
          <div class="glass-card" style="padding: 1rem; text-align: center; background: rgba(255,255,255,0.01)">
            <h5 style="color: var(--text-secondary); font-size: 0.75rem; text-transform: uppercase; margin-bottom: 0.5rem">Domain Expertise</h5>
            <p style="font-size: 1.5rem; font-weight: 700">${rank.breakdown.domain_experience_score}%</p>
          </div>
        </div>

        <div style="margin-bottom: 1.5rem">
          <h4 style="margin-bottom: 0.75rem">Recruiter Justifications</h4>
          <ul style="list-style-type: none; padding: 0">${explanationsHtml}</ul>
        </div>

        ${gapHtml}

        <div>
          <h4 style="margin-bottom: 0.75rem">Chronological Career History</h4>
          <div style="position: relative; border-left: 2px solid var(--glass-border); margin-left: 10px; padding-left: 20px">
            ${rolesHtml}
          </div>
        </div>
      `;
      resultsContainer.appendChild(detailCard);
    }

    container.appendChild(controllerCard);
    container.appendChild(resultsContainer);
  }

  root.appendChild(container);
}

// Initial Loading Entrypoint
async function init() {
  render(); // Initial empty state layout
  await fetchJobs();
  await fetchCandidates();
  render(); // State-loaded render
}

document.addEventListener('DOMContentLoaded', init);
// Run anyway if DOM already loaded
if (document.readyState === 'interactive' || document.readyState === 'complete') {
  init();
}
