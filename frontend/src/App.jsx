import React, { useState, useEffect } from 'react'

export default function App() {
  const [jobs, setJobs] = useState([])
  const [candidates, setCandidates] = useState([])
  const [selectedJobId, setSelectedJobId] = useState('')
  const [matchData, setMatchData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('jobs')
  const [selectedCandDetail, setSelectedCandDetail] = useState(null)
  
  // Weights adjuster state
  const [weights, setWeights] = useState({
    semantic: 0.3,
    ontology: 0.4,
    experience: 0.2,
    domain: 0.1
  })
  
  // Job creation form
  const [jdTitle, setJdTitle] = useState('')
  const [jdText, setJdText] = useState('')
  
  // Notifications
  const [notification, setNotification] = useState(null)

  const showNotification = (msg, type = 'success') => {
    setNotification({ msg, type })
    setTimeout(() => setNotification(null), 4000)
  }

  useEffect(() => {
    fetchJobs()
    fetchCandidates()
  }, [])

  const fetchJobs = async () => {
    try {
      const res = await fetch('/api/jobs')
      if (res.ok) {
        const data = await res.json()
        setJobs(data)
        if (data.length > 0 && !selectedJobId) {
          setSelectedJobId(data[0].id)
        }
      }
    } catch (e) {
      console.error(e)
    }
  }

  const fetchCandidates = async () => {
    try {
      const res = await fetch('/api/candidates')
      if (res.ok) {
        const data = await res.json()
        setCandidates(data)
      }
    } catch (e) {
      console.error(e)
    }
  }

  const handleJobUpload = async (e) => {
    e.preventDefault()
    if (!jdTitle.trim() || !jdText.trim()) return
    setLoading(true)
    
    const formData = new FormData()
    formData.append('title', jdTitle)
    formData.append('raw_text', jdText)
    
    try {
      const res = await fetch('/api/jobs', {
        method: 'POST',
        body: formData
      })
      if (res.ok) {
        const data = await res.json()
        showNotification(`Job description "${data.title}" parsed and registered.`)
        setJdTitle('')
        setJdText('')
        fetchJobs()
        setSelectedJobId(data.job_id)
        setActiveTab('matching')
      } else {
        const err = await res.json()
        showNotification(err.detail || 'Failed to upload job.', 'danger')
      }
    } catch (e) {
      showNotification('Network error occurred.', 'danger')
    } finally {
      setLoading(false)
    }
  }

  const handleResumeUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setLoading(true)
    
    const formData = new FormData()
    formData.append('file', file)
    
    try {
      const res = await fetch('/api/candidates', {
        method: 'POST',
        body: formData
      })
      if (res.ok) {
        const data = await res.json()
        showNotification(`Parsed profile for ${data.name} successfully.`)
        fetchCandidates()
      } else {
        const err = await res.json()
        showNotification(err.detail || 'Failed to parse resume.', 'danger')
      }
    } catch (e) {
      showNotification('Network error occurred.', 'danger')
    } finally {
      setLoading(false)
    }
  }

  const triggerMatch = async () => {
    if (!selectedJobId) {
      showNotification('Please select or upload a Job Description first.', 'warning')
      return
    }
    setLoading(true)
    try {
      const res = await fetch(`/api/jobs/${selectedJobId}/match`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(weights)
      })
      if (res.ok) {
        const data = await res.json()
        setMatchData(data)
        setSelectedCandDetail(null)
        showNotification(`Analyzed and ranked ${data.rankings.length} candidates.`)
      } else {
        const err = await res.json()
        showNotification(err.detail || 'Matching failed.', 'danger')
      }
    } catch (e) {
      showNotification('Network error during matching.', 'danger')
    } finally {
      setLoading(false)
    }
  }

  // Pre-seed some demo profiles via API (useful for testing on empty DB)
  const loadDemoMocks = async () => {
    setLoading(true)
    try {
      // Mock profiles to feed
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
      ]
      
      const demoJd = {
        title: "Senior Machine Learning Engineer",
        raw_text: `Senior Machine Learning Engineer\nExperience: 5+ years\n\nRequired Skills:\n- Strong programming experience in Python.\n- Deep familiarity with deep learning frameworks like PyTorch.\n- Experience building production services and APIs using FastAPI.\n- Familiarity with cloud services like AWS and container orchestration.`
      }

      // Upload JD
      const jdForm = new FormData()
      jdForm.append('title', demoJd.title)
      jdForm.append('raw_text', demoJd.raw_text)
      const jdRes = await fetch('/api/jobs', { method: 'POST', body: jdForm })
      const jdResult = await jdRes.json()

      // Upload Candidates
      for (const cand of demoCandidates) {
        const fileBlob = new Blob([cand.raw_text], { type: 'text/plain' })
        const candForm = new FormData()
        candForm.append('file', fileBlob, `${cand.name.toLowerCase().replace(' ', '_')}_resume.txt`)
        await fetch('/api/candidates', { method: 'POST', body: candForm })
      }

      showNotification("Demo mock data populated successfully!")
      fetchJobs()
      fetchCandidates()
      setSelectedJobId(jdResult.job_id)
      setActiveTab('matching')
    } catch (e) {
      showNotification("Failed to load demo mocks.", "danger")
    } finally {
      setLoading(false)
    }
  }

  // Helper to find candidate profile
  const getFullCandidateProfile = (candId) => {
    return candidates.find(c => c.id === candId)
  }

  return (
    <div className="glass-container">
      {/* Toast Notification */}
      {notification && (
        <div style={{
          position: 'fixed',
          top: '20px',
          right: '20px',
          zIndex: 9999,
          padding: '1rem 1.5rem',
          borderRadius: '10px',
          boxShadow: '0 10px 25px rgba(0,0,0,0.5)',
          animation: 'slideIn 0.3s ease'
        }} className={`pill ${notification.type === 'danger' ? 'pill-danger' : notification.type === 'warning' ? 'pill-warning' : 'pill-success'}`}>
          <span>{notification.type === 'danger' ? '❌ ' : notification.type === 'warning' ? '⚠️ ' : '✅ '}</span>
          <span style={{ marginLeft: '0.5rem', textTransform: 'none', fontWeight: 500 }}>{notification.msg}</span>
        </div>
      )}

      {/* Navbar */}
      <header className="navbar">
        <div className="brand">
          <span>🧠</span> SmartHire AI
          <span style={{ fontSize: '0.75rem', verticalAlign: 'middle', padding: '0.2rem 0.5rem', marginLeft: '0.5rem', borderRadius: '4px', background: 'rgba(255,255,255,0.1)', color: 'var(--text-secondary)' }}>v1.0 MVP</span>
        </div>
        <div className="flex-gap">
          <button onClick={() => setActiveTab('jobs')} className={`btn ${activeTab === 'jobs' ? 'btn-primary' : 'btn-secondary'}`}>
            💼 Job Profiles ({jobs.length})
          </button>
          <button onClick={() => setActiveTab('candidates')} className={`btn ${activeTab === 'candidates' ? 'btn-primary' : 'btn-secondary'}`}>
            👥 Resumes ({candidates.length})
          </button>
          <button onClick={() => setActiveTab('matching')} className={`btn ${activeTab === 'matching' ? 'btn-primary' : 'btn-secondary'}`}>
            ⚖️ Scoring Engine
          </button>
        </div>
      </header>

      {/* Main Sandbox Layout */}
      {activeTab === 'jobs' && (
        <div className="grid-layout">
          {/* Create Job Section */}
          <div className="glass-card">
            <h2 style={{ marginBottom: '1rem', background: 'linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>Create Job Profile</h2>
            <form onSubmit={handleJobUpload}>
              <div className="form-group">
                <label>Job Title</label>
                <input 
                  type="text" 
                  value={jdTitle} 
                  onChange={(e) => setJdTitle(e.target.value)} 
                  placeholder="e.g. Senior Machine Learning Engineer" 
                  required
                />
              </div>
              <div className="form-group">
                <label>Job Description Text</label>
                <textarea 
                  rows="12" 
                  value={jdText} 
                  onChange={(e) => setJdText(e.target.value)} 
                  placeholder="Paste the complete job description details here. Include required frameworks, certifications, domain keywords and requested experience..." 
                  required
                />
              </div>
              <button type="submit" disabled={loading} className="btn btn-primary" style={{ width: '100%' }}>
                {loading ? 'Processing...' : '⚡ Parse & Register Job'}
              </button>
            </form>
            
            {jobs.length === 0 && (
              <div style={{ marginTop: '1.5rem', textAlign: 'center' }}>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '0.75rem' }}>No data to test?</p>
                <button onClick={loadDemoMocks} className="btn btn-secondary" style={{ width: '100%', borderStyle: 'dashed' }}>
                  📂 Load Demo Mock Stack
                </button>
              </div>
            )}
          </div>

          {/* Jobs List Section */}
          <div className="glass-card">
            <h2 style={{ marginBottom: '1.5rem' }}>Registered Job Descriptions</h2>
            {jobs.length === 0 ? (
              <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
                <p>No job descriptions parsed yet. Use the creation card to start.</p>
              </div>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Job Title</th>
                      <th>Experience Requested</th>
                      <th>Registered Date</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {jobs.map(job => (
                      <tr key={job.id}>
                        <td style={{ fontWeight: 600 }}>{job.title}</td>
                        <td>{job.preferred_years} Years</td>
                        <td>{new Date(job.created_at).toLocaleDateString()}</td>
                        <td>
                          <button 
                            onClick={() => {
                              setSelectedJobId(job.id);
                              setActiveTab('matching');
                              setMatchData(null);
                            }} 
                            className="btn btn-secondary" 
                            style={{ padding: '0.4rem 0.8rem', fontSize: '0.8rem' }}
                          >
                            Select & Score ➔
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'candidates' && (
        <div className="glass-card">
          <div className="flex-between" style={{ marginBottom: '1.5rem' }}>
            <h2>Candidate Talent Pool</h2>
            <div className="flex-gap">
              <label className="btn btn-primary" style={{ margin: 0 }}>
                📤 Upload Resume PDF/TXT
                <input 
                  type="file" 
                  accept=".pdf,.txt" 
                  onChange={handleResumeUpload} 
                  style={{ display: 'none' }}
                />
              </label>
            </div>
          </div>

          {candidates.length === 0 ? (
            <div style={{ padding: '4rem', textAlign: 'center', border: '2px dashed var(--glass-border)', borderRadius: '12px' }}>
              <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>No candidate profiles parsed in talent pool.</p>
              <button onClick={loadDemoMocks} className="btn btn-secondary">
                Load Mock Resumes
              </button>
            </div>
          ) : (
            <div className="table-container">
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
                <tbody>
                  {candidates.map(cand => (
                    <tr key={cand.id}>
                      <td style={{ fontWeight: 600, color: 'var(--primary)' }}>{cand.name}</td>
                      <td>{cand.parsed_profile.email || 'N/A'}</td>
                      <td>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem' }}>
                          {cand.parsed_profile.skills.slice(0, 6).map(s => (
                            <span key={s} className="pill" style={{ background: 'rgba(255,255,255,0.05)', textTransform: 'none' }}>{s}</span>
                          ))}
                          {cand.parsed_profile.skills.length > 6 && (
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>+{cand.parsed_profile.skills.length - 6} more</span>
                          )}
                        </div>
                      </td>
                      <td>{cand.total_experience_years} Years</td>
                      <td>
                        {cand.parsed_profile.certifications.length > 0 ? (
                          <div style={{ display: 'flex', gap: '0.3rem' }}>
                            {cand.parsed_profile.certifications.map(c => (
                              <span key={c} className="pill pill-success" style={{ fontSize: '0.65rem' }}>{c}</span>
                            ))}
                          </div>
                        ) : (
                          <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>None</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {activeTab === 'matching' && (
        <div className="grid-layout">
          {/* Config sidebar */}
          <div className="glass-card">
            <h3 style={{ marginBottom: '1rem' }}>Evaluation Target</h3>
            
            <div className="form-group">
              <label>Select Job Profile</label>
              <select 
                value={selectedJobId} 
                onChange={(e) => {
                  setSelectedJobId(e.target.value)
                  setMatchData(null)
                }}
                style={{
                  width: '100%',
                  padding: '0.75rem 1rem',
                  background: 'rgba(255,255,255,0.05)',
                  border: '1px solid var(--glass-border)',
                  borderRadius: '10px',
                  color: 'white',
                  outline: 'none'
                }}
              >
                <option value="" style={{ background: '#12131a' }}>Select job...</option>
                {jobs.map(job => (
                  <option key={job.id} value={job.id} style={{ background: '#12131a' }}>{job.title}</option>
                ))}
              </select>
            </div>

            <div style={{ margin: '1.5rem 0', borderTop: '1px solid var(--glass-border)', paddingTop: '1rem' }}>
              <h4 style={{ marginBottom: '1rem' }}>Coefficient Adjuster</h4>
              
              <div className="form-group">
                <div className="flex-between">
                  <label>Semantic Match</label>
                  <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{Math.round(weights.semantic * 100)}%</span>
                </div>
                <input 
                  type="range" min="0" max="1" step="0.05"
                  value={weights.semantic}
                  onChange={(e) => setWeights({ ...weights, semantic: parseFloat(e.target.value) })}
                  style={{ width: '100%' }}
                />
              </div>

              <div className="form-group">
                <div className="flex-between">
                  <label>Ontology Stacks</label>
                  <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{Math.round(weights.ontology * 100)}%</span>
                </div>
                <input 
                  type="range" min="0" max="1" step="0.05"
                  value={weights.ontology}
                  onChange={(e) => setWeights({ ...weights, ontology: parseFloat(e.target.value) })}
                  style={{ width: '100%' }}
                />
              </div>

              <div className="form-group">
                <div className="flex-between">
                  <label>Experience Duration</label>
                  <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{Math.round(weights.experience * 100)}%</span>
                </div>
                <input 
                  type="range" min="0" max="1" step="0.05"
                  value={weights.experience}
                  onChange={(e) => setWeights({ ...weights, experience: parseFloat(e.target.value) })}
                  style={{ width: '100%' }}
                />
              </div>

              <div className="form-group">
                <div className="flex-between">
                  <label>Domain Overlay</label>
                  <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{Math.round(weights.domain * 100)}%</span>
                </div>
                <input 
                  type="range" min="0" max="1" step="0.05"
                  value={weights.domain}
                  onChange={(e) => setWeights({ ...weights, domain: parseFloat(e.target.value) })}
                  style={{ width: '100%' }}
                />
              </div>
              
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
                Weights Sum: {Math.round((weights.semantic + weights.ontology + weights.experience + weights.domain) * 100)}%
              </p>
            </div>

            <button 
              onClick={triggerMatch} 
              disabled={loading || !selectedJobId} 
              className="btn btn-primary" 
              style={{ width: '100%', padding: '1rem' }}
            >
              {loading ? 'Evaluating Model...' : '🔍 Trigger AI Match'}
            </button>
          </div>

          {/* Ranking & Explanations Panel */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
            <div className="glass-card">
              <h2 style={{ marginBottom: '1rem' }}>Ranked Talent Candidates</h2>
              {!matchData ? (
                <div style={{ padding: '4rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
                  <p>Click "Trigger AI Match" to evaluate the candidate database against the selected Job Description.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  {matchData.rankings.map((rank, index) => {
                    const profile = getFullCandidateProfile(rank.candidate_id)
                    return (
                      <div 
                        key={rank.candidate_id} 
                        onClick={() => setSelectedCandDetail(rank)}
                        className={`list-item flex-between ${selectedCandDetail?.candidate_id === rank.candidate_id ? 'active' : ''}`}
                        style={{ border: '1px solid rgba(255,255,255,0.05)', margin: 0 }}
                      >
                        <div>
                          <div className="flex-gap">
                            <span style={{ fontWeight: 800, color: 'var(--text-secondary)' }}>#{index + 1}</span>
                            <span style={{ fontWeight: 700, fontSize: '1.1rem' }}>{rank.name}</span>
                            <span className={`pill ${rank.confidence_score >= 0.8 ? 'pill-success' : 'pill-warning'}`} style={{ fontSize: '0.65rem' }}>
                              conf {Math.round(rank.confidence_score * 100)}%
                            </span>
                          </div>
                          
                          <div className="flex-gap" style={{ marginTop: '0.5rem' }}>
                            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                              Exp: {profile?.total_experience_years} Years
                            </span>
                            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>•</span>
                            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                              {profile?.parsed_profile.skills.slice(0, 4).join(', ')}...
                            </span>
                          </div>
                        </div>
                        
                        <div className="score-circle" style={{ '--score': rank.total_score }}>
                          <span className="score-text">{Math.round(rank.total_score)}</span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>

            {/* Candidate Deep Dive Detail view */}
            {selectedCandDetail && (
              <div className="glass-card" style={{ animation: 'fadeIn 0.3s ease' }}>
                <div className="flex-between" style={{ borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem', marginBottom: '1.5rem' }}>
                  <div>
                    <h2 style={{ color: 'var(--primary)' }}>{selectedCandDetail.name}</h2>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Detailed Match Evaluation breakdown</p>
                  </div>
                  <div className="score-circle" style={{ '--score': selectedCandDetail.total_score, width: '80px', height: '80px' }}>
                    <span className="score-text" style={{ fontSize: '1.3rem' }}>{Math.round(selectedCandDetail.total_score)}%</span>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
                  <div className="glass-card" style={{ padding: '1rem', textAlign: 'center', background: 'rgba(255,255,255,0.01)' }}>
                    <h5 style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Semantic Similarity</h5>
                    <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>{selectedCandDetail.breakdown.semantic_similarity_score}%</p>
                  </div>
                  <div className="glass-card" style={{ padding: '1rem', textAlign: 'center', background: 'rgba(255,255,255,0.01)' }}>
                    <h5 style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Skills Ontology</h5>
                    <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>{selectedCandDetail.breakdown.ontology_skills_score}%</p>
                  </div>
                  <div className="glass-card" style={{ padding: '1rem', textAlign: 'center', background: 'rgba(255,255,255,0.01)' }}>
                    <h5 style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Experience Depth</h5>
                    <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>{selectedCandDetail.breakdown.experience_depth_score}%</p>
                  </div>
                  <div className="glass-card" style={{ padding: '1rem', textAlign: 'center', background: 'rgba(255,255,255,0.01)' }}>
                    <h5 style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Domain Expertise</h5>
                    <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>{selectedCandDetail.breakdown.domain_experience_score}%</p>
                  </div>
                </div>

                <div style={{ marginBottom: '1.5rem' }}>
                  <h4 style={{ marginBottom: '0.75rem' }}>Recruiter Justifications</h4>
                  <ul style={{ listStyleType: 'none' }}>
                    {selectedCandDetail.explanations.map((exp, i) => (
                      <li key={i} style={{ 
                        padding: '0.5rem 0.75rem', 
                        marginBottom: '0.5rem', 
                        borderRadius: '6px', 
                        background: exp.includes('Missing') || exp.includes('Warning') ? 'rgba(239, 68, 68, 0.08)' : 'rgba(255,255,255,0.02)',
                        borderLeft: `3px solid ${exp.includes('Missing') || exp.includes('Warning') ? 'var(--danger)' : 'var(--primary)'}`,
                        fontSize: '0.9rem'
                      }}>
                        {exp}
                      </li>
                    ))}
                  </ul>
                </div>

                {selectedCandDetail.missing_critical_skills.length > 0 && (
                  <div className="alert-box" style={{ background: 'rgba(239, 68, 68, 0.05)', border: '1px solid rgba(239, 68, 68, 0.15)', color: '#fca5a5', marginBottom: '1.5rem' }}>
                    <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '0.25rem' }}>Missing Critical Skills Gap</h4>
                    <p style={{ fontSize: '0.85rem' }}>
                      This profile lacks direct or transferable skills for: <span style={{ fontWeight: 700 }}>{selectedCandDetail.missing_critical_skills.join(', ')}</span>.
                    </p>
                  </div>
                )}

                <div>
                  <h4 style={{ marginBottom: '0.75rem' }}>Chronological Career History</h4>
                  <div style={{ position: 'relative', borderLeft: '2px solid var(--glass-border)', marginLeft: '10px', paddingLeft: '20px' }}>
                    {getFullCandidateProfile(selectedCandDetail.candidate_id)?.parsed_profile.roles.map((role, idx) => (
                      <div key={idx} style={{ marginBottom: '1.5rem', position: 'relative' }}>
                        {/* Timeline node */}
                        <div style={{
                          position: 'absolute',
                          left: '-27px',
                          top: '5px',
                          width: '12px',
                          height: '12px',
                          borderRadius: '50%',
                          background: 'var(--primary)',
                          boxShadow: '0 0 10px var(--primary)'
                        }}></div>
                        
                        <div className="flex-between">
                          <h5 style={{ fontWeight: 700, color: 'white' }}>{role.title}</h5>
                          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                            {Math.round(role.duration_months / 12 * 10) / 10} yrs ({role.duration_months} mos)
                          </span>
                        </div>
                        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontStyle: 'italic', marginBottom: '0.4rem' }}>{role.company}</p>
                        
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.25rem', marginTop: '0.4rem' }}>
                          {role.skills_used.map(sk => (
                            <span key={sk} className="pill" style={{ background: 'rgba(99, 102, 241, 0.08)', color: '#a5b4fc', border: '1px solid rgba(99, 102, 241, 0.15)', fontSize: '0.65rem', textTransform: 'none' }}>
                              {sk}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
