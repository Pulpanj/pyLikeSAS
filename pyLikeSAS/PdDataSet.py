# %%---------------------------------------------------------------------------
# Project:	pyLikeSAS
# Module:	PdDataSet.py
# Purpose:	implementation of pandas DataFrame extension to SAS like data set
#           It supports variable labels and formats, dataset label  and
#           allowing to use SAS like dataset options
#
# Author: 	PulpanJ@volny.cz
#
# Changes:
# 2023-12-07 - Initial coding
# 2024-12-03 - defined as class extending pandas df and using pd.df.attrs
# 2025-01-10 - added to pyLikeSAS
# 2025-01-17 - code  cleanup with Sourcey/Codium
# 2025-02-07 - case insensitive variable names/ list of var as one string
#
# ToDo:
#   - regex for keep/drop lists
# ----------------------------------------------------------------------------
# %%---------------------------------------------------------------------------
from typing import Self
from typing import Callable,Any
import pandas as pd
from pandasql import sqldf
import duckdb
from pyLikeSAS._std_varnames import _std_varnames
from pyLikeSAS._std_var_dict import _std_var_dict
# %%---------------------------------------------------------------------------
"""SAS-like dataset built on top of pandas DataFrame."""


class PdDataSet(pd.DataFrame):
    """
SAS-like dataset built on top of pandas DataFrame.

Implementation of SASlike data set including dataset options on top of pandas DataFrame, after initialization PdDataSet object provides labels, formats and dataset description metadata, similar to a SAS dataset. These are stored in ``_attrs`` attribute of the pandas DataFrame object. The ``ds_options()`` method allows to use SAS like dataset options on top of pandas DataFrame.

Attributes:
    desc (str | None):
        Dataset description stored in ``_attrs['desc']``.

    label (dict[str, str]):
        Column labels stored in ``_attrs['label']``.

    format (dict[str, str | Callable]):
        Column formatting specifications stored in
        ``_attrs['format']``.
        
Args:
    data: data for creation of pandas DataFrame

    args: positional parameters to be passed to pd.DataFrame constructor

    desc:  sets description of dataset. 

    label:  Dictionary that sets labels for columns to be used when printed.

    format:  Dictionary that sets formats of columns to be used when printed.

    kwargs: keyword parameters to be passed to pd.DataFrame constructor


Examples
---------

how to initialize PdDataSet

    # initialize PdDataSet by passing pd.DataFrame
    df = pd.read_csv("./data/class.csv")
    ds = PdDataSet(df)

{{< include ../../examples/obs_example2.qmd >}}

Examples
---------

how to initialize PdDataSet::

    # initialize PdDataSet by passing pd.DataFrame
    df = pd.read_csv("./data/class.csv")
    ds = PdDataSet(df)

    # initialize PdDataSet using pd.DataFrame constructor options
    newcomers_tuples = [
        ('Ferda', 'M', 14, 100.0, 45.00),
        ('Manicka', 'F', 13, 91.0, 40.00)
    ]
    newcomers_ds = PdDataSet(
        newcomers_tuples,
        columns=[
            'Name', 'Sex', 'Age', 'Weight', 'Height'
        ],
    )

Example how define labels and formats of PdDataSet columns:

    df = pd.read_csv("./data/class.csv")
    ds = PdDataSet(
        df,
        label={ 'Name':'Name of student in uppercase' },
                '   Height':'Height of student in inches'
            },
        format={
                'Name':formatting_function,
                'Age':'{:,.0f}'
            }
        )
    """

    def __init__(
        self,
        data: pd.DataFrame | dict | list,
        *args: Any,
        desc: str | None = None,
        label: dict[str, str] | None = None,
        format: dict[str, str | Callable] | None = None,
        **kwargs: Any
    ) -> Self:  # type: ignore

        super().__init__(data, *args, **kwargs)  # type: ignore
        self.attrs['desc'] = desc
        if label is None:
            label = {}
        self.attrs['label'] = label
        if format is None:
            format = {}
        self.attrs['format'] = format


    @property
    def _constructor(self):
        """
_constructor:
A property that returns the PdDataSet class itself, used for inheritance and construction of new PdDataSet objects.
        """
        return PdDataSet


    def ds_options(
        self,
        obs: int | tuple | list[tuple] | None = None,
        firstobs: int | None = None,
        where: str | None = None,
        sql: str | None = None,
        keep: str | list[str] | None = None,
        drop: str | list[str] | None = None,
        rename: dict[str, str] | None = None,
        label: dict[str, str] | None = None,
        format: dict[str, str | Callable] | None = None,
        desc: str | None = None,
        sqlengine: str = 'duck',
        ducktbls: list[pd.DataFrame] | None = None,
        ducktbls_aliases: list[str] | None = None
    ) -> Self:
        '''
method that implements SAS like dataset options for PdDataSet object.

Args:
    obs:  Defines selection of observations (rows). 

    firstobs:   Sets first observation to read, obs then
        should be int and represents last observation.

    where:  SQL where clause to be applied data set.

    sql:  SQL select statement be applied.
        Use self as table name for the parent DataFrame or use other
        DataFrames as names of the other tables.

    keep: list of columns to keep.
    drop: list of columns to drop.

    rename: Dictionary that defines renaming of column names
        Example::
            rename= {   'oriname1':'newname1',
                        'oriname2':'newname2',...
                        'orinameN':'newnameN'
                    }

    label: Dictionary that sets labelsof columns to be used when printed
        Example::
            label= {    'colname1':'long label for colname1',
                        'colname2':'longest label for colname2',... 
                    }

    format: Dictionary that sets formats of columns to be used when printed
        Example::
                format= {   'colname1':formatting_function,
                        'colname2':'{:,.0f}',... 
                    }
        formatting_function is a callable function that takes a value and returns a formatted string.

    desc: sets descriptive label of dataset.
    sqlengine: name of SQL engine duckdb or pandasql
        (pandasql is used only if not set to default duckdb)
    ducktbls: List of DataFrames to be passed to duckdb
    ducktbls_aliases:  List of DataFrame
        aliases to be used in sql parameter as duckdb table names.

Returns:
    i.e. pandas DataFrame  enriched by labels + formats + description

Examples:

{{< include ../../examples/obs_example.qmd >}}
        
        '''

        df_ds_opt = self
        if sql is not None:
            if sqlengine != 'duck':
                df_ds_opt = sqldf(sql)
            else:
                db = duckdb.connect(':memory:')
                if ducktbls is not None:
                    for ith, _ in enumerate(ducktbls):
                        df_name = ducktbls_aliases[ith]  # type: ignore
                        _df1 = ducktbls[ith]
                        db.sql(
                            """ CREATE TABLE """ +
                            df_name +  # type: ignore
                            """ AS SELECT * FROM _df1"""
                        )
                df_ds_opt = db.sql(sql).df()
                db.close()

        if firstobs is not None:
            obs = (firstobs, obs)

        if obs is not None:
            if isinstance(obs, int):
                obs = (0, obs)
            obs_list = [obs] if not isinstance(obs[0], tuple) else obs
            df_subsets = [
                df_ds_opt[iobs[0]:iobs[1]] for iobs in obs_list  # type: ignore
            ]
            df_ds_opt = pd.concat(df_subsets)

        if where is not None:
            df_ds_opt = sqldf(f"SELECT * FROM self where {where}")

        if rename is not None:
            df_ds_opt = df_ds_opt.rename(columns=rename)  # type: ignore

        col_list = list(df_ds_opt.columns)  # type: ignore
        if keep is not None:
            keep = _std_varnames(keep, col_list)
            df_ds_opt = df_ds_opt[keep]  # type: ignore
        elif drop is not None:
            drop = _std_varnames(drop, col_list)
            df_ds_opt = df_ds_opt.drop(drop, axis=1)  # type: ignore

        # update attributes of output PdDataSet
        df_ds_opt = PdDataSet(df_ds_opt)

        df_ds_opt.attrs['desc'] = \
            desc if desc is not None else self.attrs['desc']

        df_ds_opt_cols = df_ds_opt.columns
        df_ds_opt.attrs['label'] = _std_var_dict(
            df_ds_opt_cols,  # type: ignore
            label,
            self.attrs['label']
        )
        df_ds_opt.attrs['format'] = _std_var_dict(
            df_ds_opt_cols,  # type: ignore
            format,
            self.attrs['format']
        )

        return df_ds_opt  # type: ignore



    # HTML representation (Jupyter, Quarto, VS Code notebooks)
    def _repr_html_(self):
        from pyLikeSAS.proc_print import proc_print
        df = proc_print(self, template="markdown", render_output=False)
        return df._repr_html_()

    # Text representation (terminal, plain notebook output)
    # def __repr__(self):
    #     return pd.DataFrame(self).__repr__()


    # def _ipython_display_(self):
    #     # dtemp=
    #     dtemp=self.ds_options(desc=self.attrs['desc'], label=self.attrs['label'], format=self.attrs['format'])
    #     #PdDataSetself,columns=self.columns,desc=self.attrs['desc'], label=self.attrs['label'], format=self.attrs['format'])
    #     print(type(dtemp))
    #     print(dtemp.attrs['label'])
    #     print(dtemp.attrs['format'])
    #     print(dtemp)
    #     return dtemp

    # def __str__(self):
    #     dtemp=self.ds_options(desc=self.attrs['desc'], label=self.attrs['label'], format=self.attrs['format'])
    #     #PdDataSetself,columns=self.columns,desc=self.attrs['desc'], label=self.attrs['label'], format=self.attrs['format'])
    #     print(type(dtemp))
    #     print(dtemp.attrs['label'])
    #     print(dtemp.attrs['format'])
    #     # print(dtemp)
    #     return dtemp

# %%---------------------------------------------------------------------------


def _debug_PdDataSet():
    from IPython.display import display
    # from icecream import ic
    # ic.enable()

    # % % [markdown]
    #  - example of initialization of PdDataSet object
    # % %---------------------------------------------------------------------------
    df = pd.read_csv("./data/class.csv")
    # print(df)
    # df.columns
    c = PdDataSet(df)  # type: ignore
    # ic(type(c))
    display(c)
    display(c.ds_options(obs=1))
    # help(PdDataSet)
    # % % [markdown]
    # ### initialize PdDataSet using pandas DataFrame named parameters
    # % %---------------------------------------------------------------------------
    newcomers_tuples = [
        ('Ferda', 'M', 14, 100.0, 45.00),
        ('Manicka', 'F', 13, 91.0, 40.00)
    ]

    newcomers_ds = PdDataSet(
        newcomers_tuples,
        columns=[
            'Name', 'Sex', 'Age', 'Weight', 'Height'
        ],
    )  # type: ignore
    display(newcomers_ds)
    # % %-----------------------------------------------------------------------
    x = c.ds_options(drop=['Sex'])
    display(x.head(3))
    display(x.head(3).ds_options(keep=['Name', 'Age']))
    display(x.head(3).ds_options(keep='name AGE'))
    # % % [markdown]
    # ### SQL query support (by alias self)
    # % %---------------------------------------------------------------------------
    sql = """
        SELECT
            a.Name,
            a.sex,
            a.age,
            b.Name,
            b.sex,
            b.age,
            a.height as heightF,
            b.height as heightM
        FROM
            self AS a,
            self AS b
        WHERE
            a.sex='F'
            AND b.sex='M'
            AND a.age > 13
            AND b.age > 14
            AND b.height > a.height
        """
    # sqldf(sql)
    # c.name

    c.ds_options(sql=sql)
    # % % [markdown]
    # ### SQL query support with more input (named) tables
    # % %---------------------------------------------------------------------------
    df1 = df
    df2 = df
    c.ds_options(
        sql="""
    SELECT
        a.*,df1.*,xdf2.*
    FROM
        self AS a,
        df1,
        xdf2
    WHERE
        a.name <> df1.name
        AND a.name <> xdf2.name
        AND a.age < df1.age
        AND df1.age < xdf2.age
        AND a.height < df1.height
        AND df1.height < xdf2.height
        AND a.weight > df1.weight
        AND df1.weight > xdf2.weight
            """,
        ducktbls=[df1, df2],
        ducktbls_aliases=['df1', 'xdf2']
    )
    # % % [markdown]
    # ###  selection of observations + where option
    # % %---------------------------------------------------------------------------
    display(c.ds_options(obs=(5, -1)))
    x = c.ds_options(
        obs=[(5, 7), (12, -2)],
        keep='Name',
        where="age>14")
    display(x)
    # % %---------------------------------------------------------------------------
    print(x.attrs['desc'])
    # % % [markdown]
    # -  several options all together
    # % %---------------------------------------------------------------------------
    sql = """
        select
        *,
        (Weight*0.45359237)/(Height*2.54/100)**2 as BMI
        from self
        """

    z = c.ds_options(
        sql=sql,
        drop='Sex',
        obs=(3, 14),
        rename={'Name': 'FirstName'},
        label={
            'FirstName': 'long label first name',
            'age': 'long label age',
        },
        format={
            'age': '{:08d}',
            'weight': '{:,.6f}',
        }
    )
    display(z)
    z.attrs
# %%---------------------------------------------------------------------------


if __name__ == "__main__":
    print('running test_data_step()...')
    print(PdDataSet.__doc__)
    help(PdDataSet.ds_options)
    help(PdDataSet.__init__)
    _debug_PdDataSet()
    vars(PdDataSet)
# %%
