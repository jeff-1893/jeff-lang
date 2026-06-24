#!/usr/bin/env python3
"""
====================================================
  JEFF LANG v2.0 - A Programming Language by Jeffrey Eniola
  Now with proper Jeff English syntax!
  Run: python jeff.py myprogram.jeff
====================================================
"""

import sys
import math
import os


# ====================================================
#  STEP 1: LEXER
# ====================================================

TT_NUMBER   = 'NUMBER'
TT_STRING   = 'STRING'
TT_ID       = 'ID'
TT_PLUS     = 'PLUS'
TT_MINUS    = 'MINUS'
TT_MUL      = 'MUL'
TT_DIV      = 'DIV'
TT_MOD      = 'MOD'
TT_POW      = 'POW'
TT_EQ       = 'EQ'
TT_NEQ      = 'NEQ'
TT_LT       = 'LT'
TT_GT       = 'GT'
TT_LTE      = 'LTE'
TT_GTE      = 'GTE'
TT_ASSIGN   = 'ASSIGN'
TT_LPAREN   = 'LPAREN'
TT_RPAREN   = 'RPAREN'
TT_LBRACE   = 'LBRACE'
TT_RBRACE   = 'RBRACE'
TT_COMMA    = 'COMMA'
TT_NEWLINE  = 'NEWLINE'
TT_EOF      = 'EOF'

# Jeff v2.0 Keywords - proper English!
KEYWORDS = {
    'give':      'GIVE',        # was: let
    'show':      'SHOW',        # was: print
    'check':     'CHECK',       # was: if
    'otherwise': 'OTHERWISE',   # was: else
    'keep':      'KEEP',        # was: while (part 1)
    'doing':     'DOING',       # was: while (part 2)
    'task':      'TASK',        # was: func
    'sendback':  'SENDBACK',    # was: return
    'yes':       'YES',         # was: true
    'no':        'NO',          # was: false
    'and':       'AND',
    'or':        'OR',
    'not':       'NOT',
}


class Token:
    def __init__(self, type_, value=None, line=0):
        self.type  = type_
        self.value = value
        self.line  = line

    def __repr__(self):
        return f'Token({self.type}, {self.value!r})'


class JeffError(Exception):
    def __init__(self, message, line=0):
        self.message = message
        self.line    = line
        super().__init__(message)

    def __str__(self):
        if self.line:
            return f'[Line {self.line}] Jeff says: {self.message}'
        return f'Jeff says: {self.message}'


def tokenize(source):
    tokens = []
    lines  = source.split('\n')

    for line_num, line in enumerate(lines, start=1):
        i = 0

        if not line.strip():
            continue

        while i < len(line):
            ch = line[i]

            # Skip whitespace
            if ch in ' \t':
                i += 1
                continue

            # @ comment - rest of line ignored
            if ch == '@':
                break

            # Numbers
            if ch.isdigit() or (ch == '.' and i+1 < len(line) and line[i+1].isdigit()):
                num = ''
                while i < len(line) and (line[i].isdigit() or line[i] == '.'):
                    num += line[i]
                    i   += 1
                tokens.append(Token(TT_NUMBER, float(num), line_num))
                continue

            # Strings
            if ch == '"':
                i += 1
                string = ''
                while i < len(line) and line[i] != '"':
                    if line[i] == '\\' and i+1 < len(line):
                        escape = line[i+1]
                        if escape == 'n':   string += '\n'
                        elif escape == 't': string += '\t'
                        else:               string += escape
                        i += 2
                    else:
                        string += line[i]
                        i      += 1
                if i >= len(line):
                    raise JeffError('String not closed - missing closing "', line_num)
                i += 1
                tokens.append(Token(TT_STRING, string, line_num))
                continue

            # Identifiers and keywords
            if ch.isalpha() or ch == '_':
                word = ''
                while i < len(line) and (line[i].isalnum() or line[i] == '_'):
                    word += line[i]
                    i    += 1
                token_type = KEYWORDS.get(word, TT_ID)
                tokens.append(Token(token_type, word, line_num))
                continue

            # Two-character operators
            two = ch + (line[i+1] if i+1 < len(line) else '')
            if two == '==': tokens.append(Token(TT_EQ,  '==', line_num)); i += 2; continue
            if two == '!=': tokens.append(Token(TT_NEQ, '!=', line_num)); i += 2; continue
            if two == '<=': tokens.append(Token(TT_LTE, '<=', line_num)); i += 2; continue
            if two == '>=': tokens.append(Token(TT_GTE, '>=', line_num)); i += 2; continue

            # Single-character operators
            single = {
                '+': TT_PLUS,   '-': TT_MINUS,  '*': TT_MUL,    '/': TT_DIV,
                '%': TT_MOD,    '^': TT_POW,    '(': TT_LPAREN, ')': TT_RPAREN,
                '{': TT_LBRACE, '}': TT_RBRACE, '=': TT_ASSIGN,
                '<': TT_LT,     '>': TT_GT,     ',': TT_COMMA,
            }
            if ch in single:
                tokens.append(Token(single[ch], ch, line_num))
                i += 1
                continue

            raise JeffError(f"I don't know this character: '{ch}'", line_num)

        tokens.append(Token(TT_NEWLINE, None, line_num))

    tokens.append(Token(TT_EOF, None, 0))
    return tokens


# ====================================================
#  STEP 2: PARSER
# ====================================================

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos    = 0

    def peek(self):
        return self.tokens[self.pos]

    def consume(self, expected_type=None):
        tok = self.tokens[self.pos]
        if expected_type and tok.type != expected_type:
            raise JeffError(
                f"Expected '{expected_type}' but got '{tok.value or tok.type}'",
                tok.line
            )
        self.pos += 1
        return tok

    def check(self, *types):
        return self.peek().type in types

    def skip_newlines(self):
        while self.check(TT_NEWLINE):
            self.consume()

    def parse_program(self):
        statements = []
        self.skip_newlines()
        while not self.check(TT_EOF):
            stmt = self.parse_statement()
            if stmt is not None:
                statements.append(stmt)
            self.skip_newlines()
        return ('program', statements)

    def parse_statement(self):
        tok = self.peek()

        if tok.type == 'GIVE':      return self.parse_give()
        if tok.type == 'SHOW':      return self.parse_show()
        if tok.type == 'CHECK':     return self.parse_check()
        if tok.type == 'KEEP':      return self.parse_keep()
        if tok.type == 'TASK':      return self.parse_task()
        if tok.type == 'SENDBACK':  return self.parse_sendback()
        if tok.type == TT_NEWLINE:  self.consume(); return None
        if tok.type == TT_EOF:      return None

        # Reassignment: x = something
        if tok.type == TT_ID and self.pos+1 < len(self.tokens) and \
           self.tokens[self.pos+1].type == TT_ASSIGN:
            return self.parse_reassign()

        expr = self.parse_expr()
        self.skip_newlines()
        return ('expr_stmt', expr)

    def parse_give(self):
        line = self.peek().line
        self.consume('GIVE')
        name = self.consume(TT_ID).value
        self.consume(TT_ASSIGN)
        value = self.parse_expr()
        self.skip_newlines()
        return ('give', name, value, line)

    def parse_reassign(self):
        name = self.consume(TT_ID).value
        line = self.peek().line
        self.consume(TT_ASSIGN)
        value = self.parse_expr()
        self.skip_newlines()
        return ('reassign', name, value, line)

    def parse_show(self):
        line = self.peek().line
        self.consume('SHOW')
        value = self.parse_expr()
        self.skip_newlines()
        return ('show', value, line)

    def parse_check(self):
        line = self.peek().line
        self.consume('CHECK')
        condition = self.parse_comparison()
        self.consume(TT_LBRACE)
        self.skip_newlines()
        body = []
        while not self.check(TT_RBRACE) and not self.check(TT_EOF):
            s = self.parse_statement()
            if s: body.append(s)
        self.consume(TT_RBRACE)
        self.skip_newlines()
        else_body = []
        if self.check('OTHERWISE'):
            self.consume('OTHERWISE')
            self.consume(TT_LBRACE)
            self.skip_newlines()
            while not self.check(TT_RBRACE) and not self.check(TT_EOF):
                s = self.parse_statement()
                if s: else_body.append(s)
            self.consume(TT_RBRACE)
            self.skip_newlines()
        return ('check', condition, body, else_body, line)

    def parse_keep(self):
        line = self.peek().line
        self.consume('KEEP')
        self.consume('DOING')
        condition = self.parse_comparison()
        self.consume(TT_LBRACE)
        self.skip_newlines()
        body = []
        while not self.check(TT_RBRACE) and not self.check(TT_EOF):
            s = self.parse_statement()
            if s: body.append(s)
        self.consume(TT_RBRACE)
        self.skip_newlines()
        return ('keep', condition, body, line)

    def parse_task(self):
        line = self.peek().line
        self.consume('TASK')
        name = self.consume(TT_ID).value
        self.consume(TT_LPAREN)
        params = []
        if not self.check(TT_RPAREN):
            params.append(self.consume(TT_ID).value)
            while self.check(TT_COMMA):
                self.consume(TT_COMMA)
                params.append(self.consume(TT_ID).value)
        self.consume(TT_RPAREN)
        self.consume(TT_LBRACE)
        self.skip_newlines()
        body = []
        while not self.check(TT_RBRACE) and not self.check(TT_EOF):
            s = self.parse_statement()
            if s: body.append(s)
        self.consume(TT_RBRACE)
        self.skip_newlines()
        return ('task', name, params, body, line)

    def parse_sendback(self):
        line = self.peek().line
        self.consume('SENDBACK')
        value = self.parse_expr()
        self.skip_newlines()
        return ('sendback', value, line)

    def parse_comparison(self):
        left = self.parse_expr()
        cmp_ops = {
            TT_EQ: '==', TT_NEQ: '!=',
            TT_LT: '<',  TT_GT:  '>',
            TT_LTE: '<=', TT_GTE: '>='
        }
        if self.peek().type in cmp_ops:
            op    = cmp_ops[self.consume().type]
            right = self.parse_expr()
            return ('compare', op, left, right)
        return ('bool_expr', left)

    def parse_expr(self):   return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check('OR'):
            self.consume()
            right = self.parse_and()
            left  = ('or', left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.check('AND'):
            self.consume()
            right = self.parse_not()
            left  = ('and', left, right)
        return left

    def parse_not(self):
        if self.check('NOT'):
            self.consume()
            return ('not', self.parse_not())
        return self.parse_add_sub()

    def parse_add_sub(self):
        left = self.parse_mul_div()
        while self.check(TT_PLUS, TT_MINUS):
            op    = self.consume().type
            right = self.parse_mul_div()
            left  = ('binop', op, left, right)
        return left

    def parse_mul_div(self):
        left = self.parse_pow()
        while self.check(TT_MUL, TT_DIV, TT_MOD):
            op    = self.consume().type
            right = self.parse_pow()
            left  = ('binop', op, left, right)
        return left

    def parse_pow(self):
        base = self.parse_unary()
        if self.check(TT_POW):
            self.consume()
            exp  = self.parse_pow()
            return ('binop', TT_POW, base, exp)
        return base

    def parse_unary(self):
        if self.check(TT_MINUS):
            self.consume()
            return ('negate', self.parse_primary())
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()

        if tok.type == TT_NUMBER:
            self.consume()
            v = tok.value
            return ('num', int(v) if v == int(v) else v)

        if tok.type == TT_STRING:
            self.consume()
            return ('str', tok.value)

        if tok.type == 'YES':
            self.consume(); return ('bool', True)

        if tok.type == 'NO':
            self.consume(); return ('bool', False)

        if tok.type == TT_ID:
            name = tok.value
            self.consume()
            if self.check(TT_LPAREN):
                self.consume(TT_LPAREN)
                args = []
                if not self.check(TT_RPAREN):
                    args.append(self.parse_expr())
                    while self.check(TT_COMMA):
                        self.consume(TT_COMMA)
                        args.append(self.parse_expr())
                self.consume(TT_RPAREN)
                return ('call', name, args, tok.line)
            return ('var', name, tok.line)

        if tok.type == TT_LPAREN:
            self.consume()
            expr = self.parse_expr()
            self.consume(TT_RPAREN)
            return ('group', expr)

        raise JeffError(f"I don't understand '{tok.value or tok.type}' here", tok.line)


# ====================================================
#  STEP 3: INTERPRETER
# ====================================================

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Environment:
    def __init__(self, parent=None):
        self.vars   = {}
        self.parent = parent

    def get(self, name, line=0):
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name, line)
        raise JeffError(f"'{name}' doesn't exist - did you forget to use 'give'?", line)

    def set(self, name, value):
        self.vars[name] = value

    def assign(self, name, value, line=0):
        if name in self.vars:
            self.vars[name] = value
            return
        if self.parent:
            self.parent.assign(name, value, line)
            return
        raise JeffError(f"'{name}' not declared. Use 'give {name} = ...' first.", line)


BUILTINS = {
    'sqrt':  lambda args: math.sqrt(args[0]),
    'abs':   lambda args: abs(args[0]),
    'floor': lambda args: math.floor(args[0]),
    'ceil':  lambda args: math.ceil(args[0]),
    'round': lambda args: round(args[0]),
    'log':   lambda args: math.log(args[0]),
    'log10': lambda args: math.log10(args[0]),
    'sin':   lambda args: math.sin(args[0]),
    'cos':   lambda args: math.cos(args[0]),
    'tan':   lambda args: math.tan(args[0]),
    'max':   lambda args: max(args),
    'min':   lambda args: min(args),
    'len':   lambda args: len(str(args[0])),
    'str':   lambda args: str(args[0]),
    'num':   lambda args: float(args[0]),
}


class Interpreter:
    def __init__(self):
        self.global_env = Environment()
        self.global_env.set('PI', math.pi)
        self.global_env.set('E',  math.e)

    def run(self, ast):
        if ast[0] == 'program':
            for stmt in ast[1]:
                self.exec_stmt(stmt, self.global_env)

    def exec_stmt(self, node, env):
        if node is None: return
        t = node[0]

        if t == 'give':
            _, name, expr, line = node
            env.set(name, self.eval(expr, env))

        elif t == 'reassign':
            _, name, expr, line = node
            env.assign(name, self.eval(expr, env), line)

        elif t == 'show':
            _, expr, line = node
            print(self.display(self.eval(expr, env)))

        elif t == 'check':
            _, cond, body, else_body, line = node
            chosen = body if self.eval_cond(cond, env) else else_body
            inner  = Environment(parent=env)
            for stmt in chosen:
                self.exec_stmt(stmt, inner)

        elif t == 'keep':
            _, cond, body, line = node
            limit = 100000
            count = 0
            while self.eval_cond(cond, env):
                inner = Environment(parent=env)
                for stmt in body:
                    self.exec_stmt(stmt, inner)
                count += 1
                if count >= limit:
                    raise JeffError("Loop ran too many times - possible infinite loop", line)

        elif t == 'task':
            _, name, params, body, line = node
            env.set(name, ('__task__', params, body, env))

        elif t == 'sendback':
            _, expr, line = node
            raise ReturnSignal(self.eval(expr, env))

        elif t == 'expr_stmt':
            self.eval(node[1], env)

    def eval(self, node, env):
        t = node[0]

        if t == 'num':  return node[1]
        if t == 'str':  return node[1]
        if t == 'bool': return node[1]

        if t == 'var':
            _, name, line = node
            return env.get(name, line)

        if t == 'group':  return self.eval(node[1], env)
        if t == 'negate': return -self.eval(node[1], env)
        if t == 'not':    return not self.eval(node[1], env)
        if t == 'and':    return self.eval(node[1], env) and self.eval(node[2], env)
        if t == 'or':     return self.eval(node[1], env) or  self.eval(node[2], env)

        if t == 'binop':
            _, op, ln, rn = node
            left  = self.eval(ln, env)
            right = self.eval(rn, env)
            if op == TT_PLUS:
                if isinstance(left, str) or isinstance(right, str):
                    return self.display(left) + self.display(right)
                return left + right
            if op == TT_MINUS: return left - right
            if op == TT_MUL:   return left * right
            if op == TT_DIV:
                if right == 0: raise JeffError("You can't divide by zero!")
                return left / right
            if op == TT_MOD:   return left % right
            if op == TT_POW:   return left ** right

        if t == 'compare':
            _, op, ln, rn = node
            left  = self.eval(ln, env)
            right = self.eval(rn, env)
            return {
                '==': left == right, '!=': left != right,
                '<':  left <  right, '>':  left >  right,
                '<=': left <= right, '>=': left >= right,
            }[op]

        if t == 'bool_expr':
            return bool(self.eval(node[1], env))

        if t == 'call':
            _, name, arg_nodes, line = node
            args = [self.eval(a, env) for a in arg_nodes]

            if name in BUILTINS:
                try:    return BUILTINS[name](args)
                except Exception as ex: raise JeffError(str(ex), line)

            func = env.get(name, line)
            if not (isinstance(func, tuple) and func[0] == '__task__'):
                raise JeffError(f"'{name}' is not a task", line)

            _, params, body, closure_env = func
            if len(args) != len(params):
                raise JeffError(
                    f"'{name}' needs {len(params)} input(s), you gave {len(args)}", line)

            func_env = Environment(parent=closure_env)
            for p, a in zip(params, args):
                func_env.set(p, a)

            try:
                for stmt in body:
                    self.exec_stmt(stmt, func_env)
            except ReturnSignal as ret:
                return ret.value
            return None

        raise JeffError(f"Unknown node: {t}")

    def eval_cond(self, node, env):
        if node[0] in ('compare', 'bool_expr'):
            return bool(self.eval(node, env))
        return bool(self.eval(node, env))

    def display(self, value):
        if isinstance(value, bool): return 'yes' if value else 'no'
        if isinstance(value, float) and value == int(value): return str(int(value))
        return str(value)


# ====================================================
#  MAIN
# ====================================================

def run_file(filepath):
    if not os.path.exists(filepath):
        print(f"Jeff can't find the file: '{filepath}'")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        source = f.read()

    if not source.strip():
        print("(empty file - nothing to run)")
        return

    try:
        tokens      = tokenize(source)
        parser      = Parser(tokens)
        ast         = parser.parse_program()
        interpreter = Interpreter()
        interpreter.run(ast)

    except JeffError as e:
        print(f"\n  ❌ {e}\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n(stopped)")
        sys.exit(0)


def show_help():
    print("""
  ╔══════════════════════════════════════╗
  ║   JEFF LANG v2.0                     ║
  ║   A language by Jeffrey Eniola       ║
  ╚══════════════════════════════════════╝

  Usage:
    python jeff.py myprogram.jeff

  JEFF SYNTAX:

    Variables:    give x = 10
    Reassign:     x = 20
    Show output:  show x
    Comments:     @ this is ignored

    Math:         + - * / % ^
    Strings:      "Hello " + name
    Booleans:     yes / no

    Comparisons:  == != < > <= >=
    Logic:        and  or  not

    If/Else:
      check score >= 70 {
          show "You passed!"
      } otherwise {
          show "Study more"
      }

    Loop:
      keep doing i < 10 {
          show i
          i = i + 1
      }

    Functions:
      task add(a, b) {
          sendback a + b
      }
      show add(3, 4)

    Built-ins:
      sqrt  abs  round  floor  ceil
      sin   cos  tan    log    log10
      max   min  str    num    len

    Constants:   PI   E
""")


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        show_help()
    else:
        run_file(sys.argv[1])
