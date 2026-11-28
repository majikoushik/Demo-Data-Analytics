% Q1a: Grades are attempts, not a single final status.
passed(S,C) :- completed(S,C,G), G >= 50.
failed(S,C) :- completed(S,C,G), G < 50.

% Direct and transitive prerequisites (least fixed point).
requires(C,P) :- prerequisite(C,P).
requires(C,P) :- prerequisite(C,X), requires(X,P).

% An existential witness to an unsatisfied prerequisite.
missingPrereq(S,C) :- student(S,_,_), requires(C,P), not passed(S,P).

% All prerequisites satisfied iff no missing prerequisite exists.
canTake(S,C) :- student(S,_,_), course(C,_,_,_), not passed(S,C), not missingPrereq(S,C).

% A course cannot directly or indirectly require itself.
:- requires(C,C).
% Grades must be in the conventional 0--100 range.
:- completed(S,C,G), G < 0.
:- completed(S,C,G), G > 100.
