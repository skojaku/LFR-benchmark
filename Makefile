CXX ?= g++
CXXFLAGS ?= -O3 -funroll-loops

lfr/benchmark: src/benchm.cpp $(wildcard src/*.cpp)
	$(CXX) $(CXXFLAGS) -o $@ src/benchm.cpp

clean:
	rm -f lfr/benchmark
