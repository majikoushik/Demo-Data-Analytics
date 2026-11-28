% Q1: maximum via a finite set, comparison and stratified negation.
targetGrade(G) :- university(U), universityName(U,"University of Toronto"), course(C), courseUniversity(C,U), courseCode(C,"mie444"), offering(O), offeringCourse(O,C), transcriptEntry(R), recordOffering(R,O), grade(R,G).
beatenGrade(G) :- targetGrade(G), targetGrade(H), H > G.
query1(G) :- targetGrade(G), not beatenGrade(G).

% Q2 intentionally omitted: regex/substring inspection of opaque code strings
% is unavailable in the assignment's plain Datalog vocabulary.

% Q3: two distinct catalog courses, not two offerings of the same course.
profTeaches(P,C) :- offering(O), taughtBy(O,P), professor(P), offeringCourse(O,C).
query3(F,L) :- profTeaches(P,C1), profTeaches(P,C2), C1 != C2, hasFirstName(P,F), hasLastName(P,L).

% Shared helper: student has taken an offering taught by the professor.
tookWith(S,P) :- transcriptEntry(R), recordStudent(R,S), student(S), recordOffering(R,O), offering(O), taughtBy(O,P), professor(P).
query4(F,L) :- tookWith(S,P), hasFirstName(P,"Patrick"), hasLastName(P,"Flores"), hasFirstName(S,F), hasLastName(S,L).
tookKelsey(S) :- tookWith(S,P), hasFirstName(P,"Kelsey"), hasLastName(P,"Lewis").
query5(F,L) :- student(S), hasFirstName(S,F), hasLastName(S,L), not tookKelsey(S).

% Q6: distinct catalog courses; failing a retake of the same course is excluded.
tookCourse(S,C,G) :- transcriptEntry(R), recordStudent(R,S), student(S), recordOffering(R,O), offering(O), offeringCourse(O,C), grade(R,G).
query6(F,L) :- tookCourse(S,C1,_), courseTitle(C1,"Control Systems I"), tookCourse(S,C2,G), C1 != C2, G <= 49, hasFirstName(S,F), hasLastName(S,L).

% Q7: replicate the two subclass implications because step 8 exports no ontology.
person(P) :- student(P).
person(P) :- professor(P).
query7(F,L,E) :- person(P), hasFirstName(P,F), hasLastName(P,L), hasEmail(P,E).
