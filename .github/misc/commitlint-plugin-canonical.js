// Local commitlint rule: canonical commits carry one or more :emoji: scope tokens;
// tooling automation keeps its own allow-listed scopes (release/deps).
const EMOJI_TOKEN = /^:[a-z0-9_+-]+:$/;
const EMOJI_SCOPE = /^:[a-z0-9_+-]+:(?:[\s,]+:[a-z0-9_+-]+:)*$/;
const AUTOMATION_SCOPES = {
  chore: ['release', 'deps', 'deps-dev'],
  build: ['deps'],
};

module.exports = {
  rules: {
    'canonical-scope': ({ type, scope }) => {
      const automation =
        Boolean(type) &&
        Object.prototype.hasOwnProperty.call(AUTOMATION_SCOPES, type) &&
        AUTOMATION_SCOPES[type].includes(scope);
      const emojiScope =
        typeof scope === 'string' &&
        scope.split(/[\s,]+/).every((token) => EMOJI_TOKEN.test(token)) &&
        EMOJI_SCOPE.test(scope);
      return [
        Boolean(scope) && (emojiScope || automation),
        'use <type>(:emoji:): <summary> or an allowed automation scope; ' +
          'see .github/skills/_shared/gitmoji.md and /het-commit',
      ];
    },
  },
};
