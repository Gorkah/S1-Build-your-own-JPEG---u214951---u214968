class RunLengthEncoding:
    def encode(self, values):
        if len(values) == 0:
            return []
        result = []
        current_value, count = values[0], 1
        for value in values[1:]:
            if value == current_value:
                count += 1
            else:
                result.append((current_value, count))
                current_value, count = value, 1
        result.append((current_value, count))
        return result

    def decode(self, encoded):
        result = []
        for value, count in encoded:
            result.extend([value] * count)
        return result
