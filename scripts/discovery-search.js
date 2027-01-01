/* Shared deterministic lookup. Matches suggest tasks, never authorize actions. */
function searchDiscovery(data, query) {
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const term = normalize(query);
  if (!term) return {matching: query.trim() ? [] : data.skills, routes: query.trim() ? [] : data.routes};
  const stop = new Set("a an and are as at be before by can did do does for from how i in is it me my of on or please the this to was what when with you your".split(" "));
  const tokens = value => new Set(normalize(value).split(" ").filter(word => !stop.has(word)));
  const words = tokens(term);
  const contains = (text, phrase) => (` ${text} `).includes(` ${phrase} `);
  // Strip conversational prefixes only at the start of a request. Keep the
  // original text for catalog lookups and for tasks such as "help me write".
  const polite = /^(?:(?:can|could|would) (?:you|we) |how (?:can|do) i |i (?:want|need) (?:you )?to )?(?:please )?(?:help me )?/;
  const openings = query.split(/[.!?]+/).map(part =>
    normalize(part).replace(polite, "").replace(/^(?:i (?:need|want)|do) (?:a )?(?=code review (?:for|of|on) |help )/, ""));
  const requestStart = /^(?:write|draft|give|turn|help|word|phrase|check|review|inspect|look|repair|improve|critique|explain|trace|verify|confirm|assess|plan|prepare|respond|reply|address|design|upgrade|bump|rerunning|find|what|how|why|is|does|can|could) /;
  const score = phrase => {
    const normalized = normalize(phrase);
    if (term === normalized) return 100;
    if (normalized.includes(term)) return 60;
    if (normalized.includes(" ") && contains(term, normalized)) {
      if (normalized === "code review" && /^code review (?:for|of|on) /.test(openings[0])) return 90;
      if (!requestStart.test(normalized)) return 80;
      const at = openings.findIndex(part => (part + " ").startsWith(normalized + " "));
      if (at === 0) return 90;
      return at > 0 ? 85 : 80;
    }
    const candidate = tokens(normalized);
    const overlap = [...candidate].filter(word => words.has(word)).length;
    // Two meaningful words prevent broad one-word guesses in full sentences.
    return overlap >= 2 ? 20 + 20 * overlap / Math.max(candidate.size, words.size) : 0;
  };
  const matching = data.skills.filter(s => [s.id, s.label, ...s.historical_names].some(name => {
    const normalized = normalize(name);
    return normalized.includes(term) || (normalized.includes(" ") && contains(term, normalized));
  }) || normalize(s.description).includes(term));
  // A leading skill selector names the requested workflow. A skill
  // mentioned inside a prompt or a review is only part of its subject.
  const first = query.trim().toLowerCase().replace(/\s+/g, " ").replace(polite, "");
  const selector = first.match(/^(?:(?:use|invoke|with) )?`?[$/]?(?:([a-z0-9-]+):)?([a-z0-9]+(?:-[a-z0-9]+)+)`?(?=[ ,:]|$)/);
  // A bare lookup still shows all related entries, including optional skills.
  const selected = selector && first !== selector[2] && data.skills.find(s =>
    (!selector[1] || s.pack === selector[1]) &&
    (s.id === selector[2] || s.historical_names.includes(selector[2])));
  const ranked = data.routes.map((route, index) => {
    // Only score a task phrase when it occurs in full. Sharing words with
    // "trace request flow" must not turn "fix the request flow" into a match.
    const tasks = (route.task_phrases || []).filter(phrase => contains(term, normalize(phrase)));
    const phrases = [route.label, ...route.search_phrases, ...tasks];
    const scores = phrases.map(score);
    const best = Math.max(...scores, matching.some(s => route.search_skills.includes(s.id)) ? 10 : 0);
    // A specific task inside a sentence outranks its generic phrase, such as
    // "prepare my change for code review" before "code review". Keep the
    // existing thresholds and registry order for equally specific matches.
    const specificity = best >= 80 ? Math.max(...phrases.map((phrase, i) =>
      scores[i] === best ? tokens(phrase).size : 0)) : 0;
    return {route, index, score: best, specificity};
  }).filter(item => item.score > 0);
  ranked.sort((a,b) => b.score - a.score || b.specificity - a.specificity || a.index - b.index);
  // A full intermittent symptom refines general diagnosis, even in a
  // second sentence. Do not leapfrog another task or promote a negated clue.
  const [firstMatch, next] = ranked;
  if (firstMatch?.route.id === "diagnose" && next?.route.id === "diagnose-nondeterminism"
      && next.score >= 80) {
    const symptoms = [...next.route.search_phrases, ...(next.route.task_phrases || [])].map(normalize);
    const supported = openings.some(part =>
      !/\b(?:no|not|never|isn t|wasn t|aren t)\b/.test(part) && symptoms.some(phrase => contains(part, phrase)));
    if (supported) [ranked[0], ranked[1]] = [next, firstMatch];
  }
  if (selected) {
    // The subject can distinguish two workflows for the same skill, but an
    // optional specialist must not displace the requested operation.
    const owners = ranked.map(item => item.route).filter(route =>
      route.primary_skill === selected.id || (route.modes || []).some(m => m.command_skill === selected.id));
    if (owners.length) return {matching, routes: owners};
  }
  const confident = ranked.some(item => item.score >= 60);
  const named = matching.length > 0;
  return {matching, routes: ranked.filter(item => confident ? item.score >= 60 : (!named || matching.some(s => item.route.search_skills.includes(s.id)))).map(item => item.route)};
}
if (typeof module !== "undefined" && module.exports) module.exports = {searchDiscovery};
