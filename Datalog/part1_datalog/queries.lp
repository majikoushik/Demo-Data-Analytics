% Q1: prerequisite code and title.
query1(P,T) :- requires(mie451,P), course(P,T,_,_).
% Q2: eligible students, first and last names.
query2(F,L) :- student(S,F,L), canTake(S,mie368).
% Q3: at least one failed attempt (even if later passed).
query3(F,L) :- student(S,F,L), failed(S,_).
% Q4: teaches at least one course, and none outside year 1.
teachesOtherYear(I) :- teaches(I,C), course(C,_,_,Y), Y != 1.
query4(F,L) :- instructor(I,F,L,_), teaches(I,C), course(C,_,_,1), not teachesOtherYear(I).
% Q5: current enrollment with a missing prerequisite.
query5(F,L,C) :- student(S,F,L), enrolled(S,C), missingPrereq(S,C).
