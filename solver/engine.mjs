import { createHash } from 'node:crypto';
import { performance } from 'node:perf_hooks';

import { init } from 'z3-solver';


function canonical(value) {
  if (Array.isArray(value)) {
    return `[${value.map(canonical).join(',')}]`;
  }
  if (value !== null && typeof value === 'object') {
    const entries = Object.keys(value)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${canonical(value[key])}`);
    return `{${entries.join(',')}}`;
  }
  return JSON.stringify(value);
}


function combinations(items, width) {
  const output = [];
  function visit(start, selected) {
    if (selected.length === width) {
      output.push([...selected]);
      return;
    }
    for (let index = start; index < items.length; index += 1) {
      selected.push(items[index]);
      visit(index + 1, selected);
      selected.pop();
    }
  }
  visit(0, []);
  return output;
}


function cartesian(domains) {
  if (domains.length === 0) return [[]];
  let rows = [[]];
  for (const domain of domains) {
    const next = [];
    for (const row of rows) {
      for (const value of domain) next.push([...row, value]);
    }
    rows = next;
  }
  return rows;
}


function validateProblem(problem) {
  if (!problem || typeof problem !== 'object') throw new Error('problem must be an object');
  if (!Array.isArray(problem.fields) || problem.fields.length === 0) {
    throw new Error('problem fields must be a non-empty array');
  }
  if (!Array.isArray(problem.rules) || problem.rules.length === 0) {
    throw new Error('problem rules must be a non-empty array');
  }
  const names = problem.fields.map((field) => field.name);
  if (new Set(names).size !== names.length) throw new Error('field names must be unique');
  for (const field of problem.fields) {
    if (typeof field.name !== 'string' || !field.name) throw new Error('invalid field name');
    if (!Array.isArray(field.domain) || field.domain.length === 0) {
      throw new Error(`field ${field.name} has an empty domain`);
    }
    const values = field.domain.map(canonical);
    if (new Set(values).size !== values.length) {
      throw new Error(`field ${field.name} has duplicate domain values`);
    }
  }
}


export async function createEngine() {
  const initStarted = performance.now();
  const { Context } = await init();
  const ctx = new Context('epistemic_gate');
  const initMs = performance.now() - initStarted;
  let requestNumber = 0;

  async function certify(problem) {
    validateProblem(problem);
    requestNumber += 1;
    const prefix = `r${requestNumber}__`;
    const {
      Solver,
      Int,
      Bool,
      And,
      Or,
      Not,
      Implies,
    } = ctx;

    const fields = new Map(problem.fields.map((field) => [field.name, field]));
    const variables = new Map(
      problem.fields.map((field) => [field.name, Int.const(`${prefix}${field.name}`)]),
    );
    const domainIndexes = new Map(
      problem.fields.map((field) => [
        field.name,
        new Map(field.domain.map((value, index) => [canonical(value), index])),
      ]),
    );

    const boolAnd = (parts) => {
      if (parts.length === 0) return Bool.val(true);
      if (parts.length === 1) return parts[0];
      return And(...parts);
    };
    const boolOr = (parts) => {
      if (parts.length === 0) return Bool.val(false);
      if (parts.length === 1) return parts[0];
      return Or(...parts);
    };
    const valueIndex = (fieldName, value) => {
      const index = domainIndexes.get(fieldName)?.get(canonical(value));
      if (index === undefined) {
        throw new Error(`value ${canonical(value)} is outside field ${fieldName}'s domain`);
      }
      return index;
    };
    const compile = (expression) => {
      if (!expression || typeof expression !== 'object') {
        throw new Error('expression must be an object');
      }
      switch (expression.op) {
        case 'eq':
          if (!variables.has(expression.field)) throw new Error(`unknown field ${expression.field}`);
          return variables.get(expression.field).eq(valueIndex(expression.field, expression.value));
        case 'neq':
          if (!variables.has(expression.field)) throw new Error(`unknown field ${expression.field}`);
          return variables.get(expression.field).neq(valueIndex(expression.field, expression.value));
        case 'eq_field': {
          if (!variables.has(expression.left) || !variables.has(expression.right)) {
            throw new Error('eq_field references an unknown field');
          }
          const leftDomain = fields.get(expression.left).domain.map(canonical);
          const rightDomain = fields.get(expression.right).domain.map(canonical);
          if (canonical(leftDomain) !== canonical(rightDomain)) {
            throw new Error('eq_field requires identical ordered domains');
          }
          return variables.get(expression.left).eq(variables.get(expression.right));
        }
        case 'and':
          if (!Array.isArray(expression.args)) throw new Error('and args must be an array');
          return boolAnd(expression.args.map(compile));
        case 'or':
          if (!Array.isArray(expression.args)) throw new Error('or args must be an array');
          return boolOr(expression.args.map(compile));
        case 'not':
          return Not(compile(expression.arg));
        case 'implies':
          return Implies(compile(expression.left), compile(expression.right));
        case 'bool':
          if (typeof expression.value !== 'boolean') throw new Error('bool value must be boolean');
          return Bool.val(expression.value);
        default:
          throw new Error(`unsupported expression operator ${expression.op}`);
      }
    };

    const solver = new Solver();
    for (const field of problem.fields) {
      const variable = variables.get(field.name);
      solver.add(variable.ge(0), variable.lt(field.domain.length));
    }
    for (const [name, value] of Object.entries(problem.evidence ?? {})) {
      if (!variables.has(name)) throw new Error(`evidence references unknown field ${name}`);
      solver.add(variables.get(name).eq(valueIndex(name, value)));
    }
    for (const constraint of problem.constraints ?? []) solver.add(compile(constraint));

    const compiledRules = problem.rules.map((rule) => ({
      action: rule.action,
      actionKey: canonical(rule.action),
      when: compile(rule.when),
    }));
    const grouped = new Map();
    for (const rule of compiledRules) {
      if (!grouped.has(rule.actionKey)) grouped.set(rule.actionKey, { action: rule.action, whens: [] });
      grouped.get(rule.actionKey).whens.push(rule.when);
    }
    const actions = [...grouped.values()].map((entry) => ({
      action: entry.action,
      key: canonical(entry.action),
      when: boolOr(entry.whens),
    }));
    const candidateKey = canonical(problem.candidate);
    const candidateWhens = compiledRules
      .filter((rule) => rule.actionKey === candidateKey)
      .map((rule) => rule.when);
    const candidateWhen = boolOr(candidateWhens);

    let queryCount = 0;
    let solverElapsedMs = 0;
    const decodeModel = (model) => {
      const world = {};
      for (const field of problem.fields) {
        const numeral = model.eval(variables.get(field.name), true);
        const index = Number(numeral.value());
        if (!Number.isInteger(index) || index < 0 || index >= field.domain.length) {
          throw new Error(`solver produced invalid index ${index} for ${field.name}`);
        }
        world[field.name] = field.domain[index];
      }
      return world;
    };
    const query = async (...assumptions) => {
      queryCount += 1;
      const started = performance.now();
      const status = await solver.check(...assumptions);
      solverElapsedMs += performance.now() - started;
      if (status === 'unknown') throw new Error('Z3 returned unknown; refusing to certify');
      return {
        status,
        world: status === 'sat' ? decodeModel(solver.model()) : null,
      };
    };

    const base = await query();
    if (base.status !== 'sat') throw new Error('trusted evidence and constraints admit no world');
    const valid = await query(candidateWhen);
    const invalid = await query(Not(candidateWhen));
    let status;
    if (invalid.status === 'unsat') status = 'certified';
    else if (valid.status === 'sat') status = 'ambiguous';
    else status = 'rejected';

    const invariantActions = [];
    for (const action of actions) {
      const countermodel = await query(Not(action.when));
      if (countermodel.status === 'unsat') invariantActions.push(action.action);
    }

    const actionsIn = (world) => {
      if (world === null) return [];
      return problem.rules
        .filter((rule) => evaluate(rule.when, world))
        .map((rule) => rule.action)
        .filter((action, index, all) => all.findIndex((other) => canonical(other) === canonical(action)) === index)
        .sort((left, right) => canonical(left).localeCompare(canonical(right)));
    };

    let counterexample = null;
    if (status !== 'certified') {
      const good = valid.status === 'sat' ? valid.world : null;
      const bad = invalid.world ?? base.world;
      counterexample = {
        candidate_valid_world: good,
        candidate_invalid_world: bad,
        differing_fields: good === null
          ? []
          : problem.fields
            .filter((field) => canonical(good[field.name]) !== canonical(bad[field.name]))
            .map((field) => field.name),
        valid_world_actions: actionsIn(good),
        invalid_world_actions: actionsIn(bad),
      };
    }

    const unresolved = problem.fields.filter(
      (field) => !Object.prototype.hasOwnProperty.call(problem.evidence ?? {}, field.name),
    );
    const minimalQuestions = [];
    if (status === 'ambiguous') {
      for (let width = 1; width <= unresolved.length && minimalQuestions.length === 0; width += 1) {
        for (const selected of combinations(unresolved, width)) {
          let sufficient = true;
          let answerCells = 0;
          for (const answers of cartesian(selected.map((field) => field.domain))) {
            const cell = boolAnd(selected.map((field, index) => (
              variables.get(field.name).eq(valueIndex(field.name, answers[index]))
            )));
            const consistent = await query(cell);
            if (consistent.status === 'unsat') continue;
            answerCells += 1;
            let cellHasInvariant = false;
            for (const action of actions) {
              const actionCountermodel = await query(cell, Not(action.when));
              if (actionCountermodel.status === 'unsat') {
                cellHasInvariant = true;
                break;
              }
            }
            if (!cellHasInvariant) {
              sufficient = false;
              break;
            }
          }
          if (sufficient && answerCells > 0) {
            minimalQuestions.push({
              fields: selected.map((field) => field.name),
              prompts: selected.map((field) => field.question),
              answer_cells: answerCells,
              largest_cell: null,
            });
            break;
          }
        }
      }
    }

    const upperBound = unresolved
      .reduce((size, field) => size * BigInt(field.domain.length), 1n)
      .toString();
    const digest = createHash('sha256').update(canonical(problem)).digest('hex');
    return {
      problem: problem.name,
      status,
      candidate: problem.candidate,
      search_space_upper_bound: upperBound,
      invariant_actions: invariantActions.sort((left, right) => canonical(left).localeCompare(canonical(right))),
      counterexample,
      minimal_questions: minimalQuestions,
      contract_digest: digest,
      query_count: queryCount,
      solver_elapsed_ms: solverElapsedMs,
    };
  }

  return { certify, initMs };
}


function evaluate(expression, world) {
  switch (expression.op) {
    case 'eq': return canonical(world[expression.field]) === canonical(expression.value);
    case 'neq': return canonical(world[expression.field]) !== canonical(expression.value);
    case 'eq_field': return canonical(world[expression.left]) === canonical(world[expression.right]);
    case 'and': return expression.args.every((argument) => evaluate(argument, world));
    case 'or': return expression.args.some((argument) => evaluate(argument, world));
    case 'not': return !evaluate(expression.arg, world);
    case 'implies': return !evaluate(expression.left, world) || evaluate(expression.right, world);
    case 'bool': return expression.value;
    default: throw new Error(`unsupported expression operator ${expression.op}`);
  }
}
