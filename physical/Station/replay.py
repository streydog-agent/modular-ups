"""Run the occupied fit and shop checks once against the same generated parts."""
from time import monotonic
from station import inventory
from assemblycheck import station_check
from boards import native
import access,controlcheck,dispatch,field,jobs,loading,manufacture,shared,smallcuts,supportcheck,wired


def replay():
    start=monotonic()
    def elapsed(what):
        print(what,round(monotonic()-start,1),'s from start',flush=True)
    parts=inventory()
    elapsed('Source')
    dispatch.step_out(parts,False)
    elapsed('STEP')
    controlcheck.check(parts)
    access.access(parts)
    elapsed('Operators and tools')
    station_check(parts)
    elapsed('Occupied boards')
    wired.check(parts)
    elapsed('Loom')
    loading.loading(parts['Station'],wired.installed())
    elapsed('Insertion')
    supportcheck.loads(supportcheck.support(parts['Station'],native('Power')))
    elapsed('Supports')
    manufacture.develop(parts)
    models=parts|shared.exchanges()
    smallcuts.make(models)
    jobs.register(models|{'Tools':field.stock()})
    elapsed('Shop schedules')


if __name__=='__main__':
    replay()
