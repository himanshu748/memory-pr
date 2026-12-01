export function witnessColumns(row) {
  const labels = { fact: 'Fact', root: 'Root', hops: 'Hop count', reason: 'Reason', path: 'Path' };
  return Object.entries(row).map(([column, value]) => [
    Object.hasOwn(labels, column) ? labels[column] : column,
    typeof value === 'string' ? value : JSON.stringify(value),
  ]);
}
