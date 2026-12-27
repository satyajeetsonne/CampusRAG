import { useState } from 'react'
import { api, ApiError } from '../services/api.js'
import { CATEGORIES } from '../utils/categories.js'

const MAX_UPLOAD_MB = 25

function initialValues() {
  return {
    file: null,
    name: '',
    category: '',
    publish_date: '',
    source_url: '',
  }
}

function UploadForm({ onUploaded }) {
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState('')
  const [isUploading, setIsUploading] = useState(false)
  const [categoryQuery, setCategoryQuery] = useState('')
  const [isCategoryOpen, setIsCategoryOpen] = useState(false)
  const [activeCategoryIndex, setActiveCategoryIndex] = useState(-1)
  const filteredCategories = CATEGORIES.filter((category) => {
    const query = categoryQuery.trim().toLowerCase()
    return !query
      || category.label.toLowerCase().includes(query)
      || category.value.toLowerCase().includes(query)
  })

  function updateValue(event) {
    const { name, value } = event.target
    setValues((current) => ({ ...current, [name]: value }))
  }

  function validate() {
    const nextErrors = {}

    if (!values.file) {
      nextErrors.file = 'Choose a PDF file.'
    } else {
      if (values.file.type && values.file.type !== 'application/pdf') {
        nextErrors.file = 'Only PDF files are accepted.'
      } else if (!values.file.name.toLowerCase().endsWith('.pdf')) {
        nextErrors.file = 'Only PDF files are accepted.'
      }
      if (values.file.size > MAX_UPLOAD_MB * 1024 * 1024) {
        nextErrors.file = `File exceeds the ${MAX_UPLOAD_MB} MB upload limit.`
      }
    }

    if (!values.name.trim()) nextErrors.name = 'Name is required.'
    if (!values.category.trim()) {
      nextErrors.category = 'Choose a category from the suggestions.'
    }
    if (!values.publish_date) nextErrors.publish_date = 'Publish date is required.'

    setErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  async function submit(event) {
    event.preventDefault()
    setMessage('')
    if (!validate()) return

    setIsUploading(true)
    try {
      const document = await api.uploadDocument(values)
      setValues(initialValues())
      setCategoryQuery('')
      setIsCategoryOpen(false)
      event.target.reset()
      setMessage(`Uploaded "${document.name}". Ingestion is ${document.ingestion_status || document.status}.`)
      onUploaded(document)
    } catch (error) {
      setMessage(
        error instanceof ApiError
          ? error.message
          : 'The upload could not be completed.',
      )
    } finally {
      setIsUploading(false)
    }
  }

  function chooseCategory(category) {
    setValues((current) => ({ ...current, category: category.value }))
    setCategoryQuery(category.label)
    setIsCategoryOpen(false)
    setActiveCategoryIndex(-1)
    setErrors((current) => {
      const nextErrors = { ...current }
      delete nextErrors.category
      return nextErrors
    })
  }

  function handleCategoryKeyDown(event) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setIsCategoryOpen(true)
      setActiveCategoryIndex((current) =>
        Math.min(current + 1, filteredCategories.length - 1),
      )
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveCategoryIndex((current) => Math.max(current - 1, 0))
    } else if (event.key === 'Enter' && isCategoryOpen && activeCategoryIndex >= 0) {
      event.preventDefault()
      chooseCategory(filteredCategories[activeCategoryIndex])
    } else if (event.key === 'Escape') {
      setIsCategoryOpen(false)
      setActiveCategoryIndex(-1)
    }
  }

  return (
    <form className="upload-form" onSubmit={submit} noValidate>
      <div className="form-field">
        <label htmlFor="upload-file">PDF file</label>
        <input
          id="upload-file"
          name="file"
          accept="application/pdf,.pdf"
          disabled={isUploading}
          onChange={(event) => setValues((current) => ({
            ...current,
            file: event.target.files?.[0] || null,
          }))}
          type="file"
        />
        {errors.file && <span className="field-error">{errors.file}</span>}
        <small>Maximum size: {MAX_UPLOAD_MB} MB</small>
      </div>

      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="upload-name">Name</label>
          <input id="upload-name" name="name" disabled={isUploading} onChange={updateValue} value={values.name} />
          {errors.name && <span className="field-error">{errors.name}</span>}
        </div>
        <div className="form-field">
          <label htmlFor="upload-category">Category</label>
          <div
            className="category-picker"
            onBlur={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget)) {
                setIsCategoryOpen(false)
              }
            }}
          >
            <input
              aria-activedescendant={
                isCategoryOpen && activeCategoryIndex >= 0
                  ? `category-option-${filteredCategories[activeCategoryIndex]?.value}`
                  : undefined
              }
              aria-autocomplete="list"
              aria-controls="category-options"
              aria-expanded={isCategoryOpen}
              aria-required="true"
              autoComplete="off"
              disabled={isUploading}
              id="upload-category"
              onChange={(event) => {
                setCategoryQuery(event.target.value)
                setValues((current) => ({ ...current, category: '' }))
                setActiveCategoryIndex(-1)
                setIsCategoryOpen(true)
              }}
              onFocus={() => setIsCategoryOpen(true)}
              onKeyDown={handleCategoryKeyDown}
              placeholder="Search categories..."
              role="combobox"
              type="text"
              value={categoryQuery}
            />
            {isCategoryOpen && (
              <div className="category-options" id="category-options" role="listbox">
                {filteredCategories.length ? filteredCategories.map((category, index) => (
                  <button
                    aria-selected={values.category === category.value}
                    className={index === activeCategoryIndex ? 'category-option active' : 'category-option'}
                    id={`category-option-${category.value}`}
                    key={category.value}
                    onClick={() => chooseCategory(category)}
                    onMouseDown={(event) => event.preventDefault()}
                    role="option"
                    type="button"
                  >
                    {category.label}
                  </button>
                )) : (
                  <p className="category-no-results">No matching categories.</p>
                )}
              </div>
            )}
          </div>
          {errors.category && <span className="field-error">{errors.category}</span>}
        </div>
        <div className="form-field">
          <label htmlFor="upload-date">Publish date</label>
          <input id="upload-date" name="publish_date" type="date" disabled={isUploading} onChange={updateValue} value={values.publish_date} />
          {errors.publish_date && <span className="field-error">{errors.publish_date}</span>}
        </div>
        <div className="form-field">
          <label htmlFor="upload-url">Source URL</label>
          <input id="upload-url" name="source_url" type="url" disabled={isUploading} onChange={updateValue} value={values.source_url} />
        </div>
      </div>

      {message && <p className="upload-message" role="status">{message}</p>}
      <button className="button" disabled={isUploading} type="submit">
        {isUploading ? 'Uploading and starting ingestion...' : 'Upload PDF'}
      </button>
    </form>
  )
}

export default UploadForm
