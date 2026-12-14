// Read-only guide rules. Host supplies authenticated actor and visible state.
export function createGuide({ read, authorize }) {
  return function advise({ actor, world, project, mode = 'on-demand', requested = false }) {
    if (!['off', 'on-demand', 'proactive'].includes(mode)) throw Error('invalid mode');
    if (mode === 'off' || (mode === 'on-demand' && !requested)) return [];
    const context = { world, project };
    if (!['film', 'fm'].includes(world)) throw Error('unknown world');
    if (!authorize(actor, 'guide:read', context)) throw Error('forbidden');
    const { state, revision } = structuredClone(read(context));
    const result = [];
    if (world === 'film' && Number.isFinite(state.musicDb) && state.musicDb >= -6 && state.dialoguePresent === true) {
      result.push({ topic: 'dialogue', evidence: { musicDb: state.musicDb, dialoguePresent: true },
        explanation: 'Music may compete with dialogue. Audition a lower music level and compare intelligibility.',
        confidence: 'heuristic', action: { action: 'music', args: { db: -12 } } });
    }
    if (world === 'fm' && Number.isFinite(state.width) && state.width < 65 &&
        Number.isFinite(state.possession) && state.possession >= 60 &&
        Number.isFinite(state.xG) && state.xG < 0.5 && state.minute >= 45) {
      result.push({ topic: 'chance-creation', evidence: { width: state.width, possession: state.possession, xG: state.xG, minute: state.minute },
        explanation: 'High possession and low chance quality may justify trying wider attacks. No outcome is guaranteed.',
        confidence: 'heuristic', action: { action: 'width', args: { width: 75 } } });
    }
    return result.map(item => ({ ...item, context: { ...context }, revision }));
  };
}
