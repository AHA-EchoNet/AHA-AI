// Model-independent, in-memory action proposal engine. Host owns authorization.
export function createEngine({ read, write, authorize, actions }) {
  const pending = new Map();
  const applied = new Map();
  let sequence = 0;
  const copy = value => structuredClone(value);
  function requireAllowed(actor, action, context) {
    if (!authorize(actor, action, context)) throw Error('forbidden');
  }
  function preview({ actor, world, project, action, args, expectedRevision }) {
    const context = { world, project };
    const key = `${world}:${action}`;
    if (!Object.hasOwn(actions, key)) throw Error('unknown action');
    requireAllowed(actor, key, context);
    const current = copy(read(context));
    if (expectedRevision !== undefined && current.revision !== expectedRevision) throw Error('stale context');
    const result = actions[key](copy(current.state), copy(args));
    const id = String(++sequence);
    pending.set(id, { actor, context, key, revision: current.revision,
      before: current.state, after: copy(result.state), explanation: result.explanation });
    return { id, before: copy(current.state), after: copy(result.state), explanation: result.explanation };
  }
  function apply({ actor, id }) {
    const p = pending.get(id);
    if (!p || p.actor !== actor) throw Error('invalid proposal');
    requireAllowed(actor, p.key, p.context);
    if (!write(p.context, p.revision, copy(p.after))) throw Error('stale proposal');
    pending.delete(id);
    applied.set(id, p);
    return { id, explanation: p.explanation, applied: true };
  }
  function undo({ actor, id }) {
    const p = applied.get(id);
    if (!p || p.actor !== actor) throw Error('invalid receipt');
    requireAllowed(actor, p.key, p.context);
    if (!write(p.context, p.revision + 1, copy(p.before))) throw Error('stale receipt');
    applied.delete(id);
    return { undone: true };
  }
  return { preview, apply, undo };
}
