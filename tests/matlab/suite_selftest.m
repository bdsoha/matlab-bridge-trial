function suite_selftest(out) %#ok<INUSD>
%SUITE_SELFTEST The test helpers notice faults.
check('same_bits sees one ulp', ~same_bits(1, 1 + eps));
check('same_bits sees another class', ~same_bits('a', 97));
check('same_bits sees negative zero', ~same_bits(0, -0));
check('same_bits accepts NaN', same_bits(NaN, NaN));
other = typecast(bitxor(typecast(NaN, 'uint64'), bitshift(uint64(1), 63)), 'double');
check('same_bits tells one NaN from another, unless asked', isnan(other) && ~same_bits(NaN, other) && same_bits({NaN}, {other}, 'any NaN'));
check('same_bits looks inside cells', ~same_bits({1, 'a'}, {1, 'b'}));
check('same_bits tells single from double', ~same_bits(single(1), 1));
check('same_bits tells sparse from full', ~same_bits(sparse(1), 1));
check('same_bits sees field order', ~same_bits(struct('a', 1, 'b', 2), struct('b', 2, 'a', 1)));
check('results of check survive "clear all"', mislocked('check'));
end
